import os
os.environ["XLA_PYTHON_CLIENT_MEM_FRACTION"] = "0.95"
os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "true"

import logging
logging.getLogger('orbax').setLevel(logging.ERROR)
logging.getLogger('absl').setLevel(logging.ERROR)

import jax
import jax.numpy as jnp
import numpy as np
import yaml
import optax
import orbax.checkpoint as oxcp
import sys
import glob

from gymnax_exchange.jaxob.config_io import load_config_from_file
from gymnax_exchange.jaxrl.MARL.ippo_rnn_JAXMARL import create_agent_configs, ActorCriticRNN, ScannedRNN
from gymnax_exchange.jaxob.jaxob_config import MultiAgentConfig, World_EnvironmentConfig
from gymnax_exchange.jaxen.marl_env import MARLEnv

# Load the BaselineAgent from Part 3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../Part 3")
from baseline_agent import BaselineAgent

def main():
    print("Loading config...")
    with open("config/rl_configs/ippo_rnn_JAXMARL_exec.yaml", "r") as f:
        config = yaml.safe_load(f)
    env_config = load_config_from_file(config["ENV_CONFIG"])
    config["world_config"] = env_config.world_config.__dict__
    config["dict_of_agents_configs"] = {k: v.__dict__ for k, v in env_config.dict_of_agents_configs.items()}
    
    agent_configs = create_agent_configs(config)
    eval_ma_config = MultiAgentConfig(
        number_of_agents_per_type=config["NUM_AGENTS_PER_TYPE"],
        dict_of_agents_configs=agent_configs,
        world_config=World_EnvironmentConfig(
            seed=config["SEED"],
            timePeriod=str(config["EvalTimePeriod"]),
            **{k: v for k, v in config["world_config"].items() if hasattr(World_EnvironmentConfig(), k) and k not in ["seed", "timePeriod"]}
        )
    )
    
    env = MARLEnv(key=jax.random.PRNGKey(0), multi_agent_config=eval_ma_config)
    
    print("Initializing networks...")
    networks = []
    for i, instance in enumerate(env.instance_list):
        network = ActorCriticRNN(env.action_spaces[i].n, config=config)
        networks.append(network)
        
    ckpt_base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkpoints/MARLCheckpoints/v4_Exec_FixedQuantsComplex_Ablations")
    run_dirs = sorted(glob.glob(os.path.join(ckpt_base, "*")), key=os.path.getmtime, reverse=True)
    if not run_dirs:
        raise FileNotFoundError(f"No run directories found under {ckpt_base}")
    ckpt_dir = os.path.join(ckpt_base, "balmy-water-8")
    latest_step = "251"
    print(f"Using checkpoint: {ckpt_dir}, step {latest_step}")
    checkpointer = oxcp.PyTreeCheckpointer()
    ckpt = checkpointer.restore(os.path.join(ckpt_dir, latest_step, "default"))
    
    agent_params_list = []
    for i in range(len(env.instance_list)):
        agent_params_list.append(ckpt['model'][i]['params'])
    print("Loaded checkpoint successfully.")
    
    NUM_EVAL_ENVS = 64  # Run more episodes to get a better accuracy sample
    
    print("Allocating memory and splitting PRNG keys...")
    rng = jax.random.PRNGKey(42)  # Use fixed seed for reproducibility
    rng, _rng = jax.random.split(rng)
    reset_rng = jax.random.split(_rng, NUM_EVAL_ENVS)
    env_params = env.default_params
    
    obsv, env_state = jax.vmap(env.reset, in_axes=(0, None))(reset_rng, env_params)
    
    h_states = [ScannedRNN.initialize_carry(NUM_EVAL_ENVS, config["GRU_HIDDEN_DIM"]) for _ in env.instance_list]
    last_done = [jnp.zeros((NUM_EVAL_ENVS)) for _ in env.instance_list]
    
    def batchify(x: jnp.ndarray, num_actors):
        return x.reshape((num_actors, -1))

    def unbatchify(x: jnp.ndarray, num_envs, num_agents):
        return x.reshape((num_envs, num_agents, -1))
    
    @jax.jit
    def get_actions(env_state, obsv, last_done, h_states):
        actions = []
        new_h_states = []
        for i, params in enumerate(agent_params_list):
            num_agents = env.multi_agent_config.number_of_agents_per_type[i]
            num_actors = NUM_EVAL_ENVS * num_agents
            
            obs_i = obsv[i]
            obs_i = batchify(obs_i, num_actors)
            
            done_i = last_done[i]
            done_i = batchify(done_i, num_actors).squeeze(-1)
            
            ac_in = (obs_i[jnp.newaxis, :], done_i[jnp.newaxis, :])
            # mode() gives the highest probability action
            h_state_out, pi, _ = networks[i].apply(params, h_states[i], ac_in)
            action = pi.mode() 
            new_h_states.append(h_state_out)
            
            action = unbatchify(action, NUM_EVAL_ENVS, num_agents)
            actions.append(action.squeeze())
            
        return actions, new_h_states

    @jax.jit
    def step_env(rng, env_state, actions):
        rng_step = jax.random.split(rng, NUM_EVAL_ENVS)
        new_obsv, new_env_state, reward, done, info = jax.vmap(env.step, in_axes=(0, 0, 0, None))(rng_step, env_state, actions, env_params)
        return new_obsv, new_env_state, done["agents"], done["__all__"], info
    
    print("Running evaluation loop and comparing with expert VWAP Baseline...")
    global_done = jnp.zeros(NUM_EVAL_ENVS, dtype=bool)
    step = 0
    max_steps = 5000  # Safety net for 30-min horizon
    
    # Track statistics
    total_predictions = 0
    correct_predictions = 0
    
    total_expert_buys = 0
    total_expert_holds = 0
    total_agent_buys = 0
    total_agent_holds = 0
    
    # True Positives (Expert BUY, Agent BUY)
    tp = 0
    fp = 0
    fn = 0

    # Initialize BaselineAgent (expert)
    expert = BaselineAgent(
        strategy="volume",
        total_qty=1200,
        batch_size=10,
        total_steps=400,  # ~380-450 steps average in 30 mins
        use_limit_orders=False,
        verbose=False,
        # We don't have total market volume ahead of time here unless we pre-calculate it, 
        # but the heuristic in the baseline agent will estimate it dynamically
    )

    while step < max_steps and not jnp.all(global_done):
        rng, step_rng = jax.random.split(rng)
        
        # Get Model Actions
        actions, h_states = get_actions(env_state, obsv, last_done, h_states)
        
        # Flatten the environments arrays for python loop
        exec_actions = np.array(actions[0]) # For the EXEC environment
        exec_agents_state = jax.tree.map(lambda x: np.array(x), env_state.agent_states[0])
        
        # Calculate Expert Labels AND compute accuracy for each active environment
        for env_idx in range(NUM_EVAL_ENVS):
            if global_done[env_idx]:
                continue
                
            # Get agent's action (0 = HOLD, 1 = BUY 10 shares)
            # Depending on shape, actions might be scalar per env if only 1 agent
            agent_action_val = int(exec_actions[env_idx]) if exec_actions.ndim == 1 else int(exec_actions[env_idx][0])
            
            # The agent is executing an action (BUY). We treat action=1 as BUY, action=0 as HOLD.
            agent_buy = (agent_action_val == 1)
            
            # Extract state to generate expert label
            rem_qty = int(exec_agents_state.task_to_execute[env_idx] - exec_agents_state.quant_executed[env_idx])
            
            # Reset expert if this is first step
            if step == 0:
                expert.reset()
                
            # Set expert internal step to match the environment step
            expert.current_step = step
            expert.batches_executed = int(exec_agents_state.quant_executed[env_idx] // 10)
            
            # In the 30-min RL environment, each episode averages ~400 steps
            time_remaining_pct = max(0.0, 1.0 - (step / 400.0))
            market_volume = 0 # Fallback estimate in BaselineAgent
            
            # Ask the expert
            expert_action, _ = expert.get_action(
                features={},
                remaining_qty=rem_qty,
                time_remaining_pct=time_remaining_pct,
                direction="buy",
                market_volume=market_volume
            )
            
            # Baseline expert returns 1/3 for buy, 0 for hold
            expert_buy = (expert_action in (1, 3))
            
            # Tally metrics
            total_predictions += 1
            if expert_buy:
                total_expert_buys += 1
            else:
                total_expert_holds += 1
                
            if agent_buy:
                total_agent_buys += 1
            else:
                total_agent_holds += 1
                
            if expert_buy == agent_buy:
                correct_predictions += 1
                
            if expert_buy and agent_buy:
                tp += 1
            elif not expert_buy and agent_buy:
                fp += 1
            elif expert_buy and not agent_buy:
                fn += 1
                
        # Step the environment
        obsv, env_state, last_done, global_done, info = step_env(step_rng, env_state, actions)
        step += 1
        
    print(f"\\n✅ Classification Evaluation Complete")
    print(f"Total Steps Evaluated (across {NUM_EVAL_ENVS} envs): {total_predictions}")
    
    accuracy = correct_predictions / total_predictions if total_predictions > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    
    print("-" * 50)
    print(f"Total Agent  BUYS: {total_agent_buys} | HOLDS: {total_agent_holds}")
    print(f"Total Expert BUYS: {total_expert_buys} | HOLDS: {total_expert_holds}")
    print("-" * 50)
    print(f"Accuracy:  {accuracy:.4f}  ({correct_predictions}/{total_predictions})")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")

if __name__ == "__main__":
    main()
