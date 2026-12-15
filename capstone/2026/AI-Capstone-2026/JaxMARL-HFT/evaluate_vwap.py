import os
os.environ["XLA_PYTHON_CLIENT_MEM_FRACTION"] = "0.95"
os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "true"

import logging
logging.getLogger('orbax').setLevel(logging.ERROR)
logging.getLogger('absl').setLevel(logging.ERROR)

import jax
import jax.numpy as jnp
import yaml
import optax
import orbax.checkpoint as oxcp
from flax.training import orbax_utils
from flax.training.train_state import TrainState
from gymnax_exchange.jaxob.config_io import load_config_from_file
from gymnax_exchange.jaxrl.MARL.ippo_rnn_JAXMARL import create_agent_configs, ActorCriticRNN, ScannedRNN
from gymnax_exchange.jaxob.jaxob_config import MultiAgentConfig, World_EnvironmentConfig
from gymnax_exchange.jaxen.marl_env import MARLEnv

def main():
    print("Loading config...")
    # 1. Load configuration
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
    
    # 2. Setup networks
    print("Initializing networks...")
    networks = []
    for i, instance in enumerate(env.instance_list):
        network = ActorCriticRNN(env.action_spaces[i].n, config=config)
        networks.append(network)
        
    import glob
    ckpt_base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkpoints/MARLCheckpoints/v4_Exec_FixedQuantsComplex_Ablations")
    run_dirs = sorted(glob.glob(os.path.join(ckpt_base, "*")), key=os.path.getmtime, reverse=True)
    if not run_dirs:
        raise FileNotFoundError(f"No run directories found under {ckpt_base}")
    latest_step = "251"
    ckpt_run_dir = os.path.join(ckpt_base, "balmy-water-8")
    print(f"Using checkpoint: {ckpt_run_dir}, step {latest_step}")
    checkpointer = oxcp.PyTreeCheckpointer()
    ckpt = checkpointer.restore(os.path.join(ckpt_run_dir, latest_step, "default"))
    
    # Extract raw parameters from the loaded dict
    agent_params_list = []
    for i in range(len(env.instance_list)):
        agent_params_list.append(ckpt['model'][i]['params'])
    print("Loaded checkpoint successfully.")
    
    # 4. Evaluation Loop
    NUM_EVAL_ENVS = 4 # Aggressive reduction for testing
    
    print("Allocating memory and splitting PRNG keys...")
    rng = jax.random.PRNGKey(0)
    rng, _rng = jax.random.split(rng)
    reset_rng = jax.random.split(_rng, NUM_EVAL_ENVS)
    env_params = env.default_params
    
    print("Running vmap(env.reset)...")
    obsv, env_state = jax.vmap(env.reset, in_axes=(0, None))(reset_rng, env_params)
    print("Finished vmap(env.reset)!")
    
    print("Initializing Recurrent Logic carries...")
    h_states = [ScannedRNN.initialize_carry(NUM_EVAL_ENVS, config["GRU_HIDDEN_DIM"]) for _ in env.instance_list]
    last_done = [jnp.zeros((NUM_EVAL_ENVS)) for _ in env.instance_list]
    
    total_slippage_bps = []
    
    def batchify(x: jnp.ndarray, num_actors):
        return x.reshape((num_actors, -1))

    def unbatchify(x: jnp.ndarray, num_envs, num_agents):
        return x.reshape((num_envs, num_agents, -1))
    
    @jax.jit
    def eval_step(env_state, obsv, last_done, h_states, rng):
        rng, _rng = jax.random.split(rng)
        actions = []
        for i, params in enumerate(agent_params_list):
            num_agents = env.multi_agent_config.number_of_agents_per_type[i]
            num_actors = NUM_EVAL_ENVS * num_agents
            
            obs_i = obsv[i]
            obs_i = batchify(obs_i, num_actors)
            
            done_i = last_done[i]
            done_i = batchify(done_i, num_actors).squeeze(-1)
            
            ac_in = (obs_i[jnp.newaxis, :], done_i[jnp.newaxis, :])
            # mode() gives the highest probability action
            h_states[i], pi, _ = networks[i].apply(params, h_states[i], ac_in)
            action = pi.mode() 
            
            action = unbatchify(action, NUM_EVAL_ENVS, num_agents)
            actions.append(action.squeeze())
            
        rng_step = jax.random.split(_rng, NUM_EVAL_ENVS)
        new_obsv, new_env_state, reward, done, info = jax.vmap(env.step, in_axes=(0, 0, 0, None))(rng_step, env_state, actions, env_params)
        
        return new_env_state, new_obsv, done["agents"], h_states, rng, done["__all__"], info
    
    print("Compiling and Running evaluation loop...")
    global_done = jnp.zeros(NUM_EVAL_ENVS, dtype=bool)
    step = 0
    # Run to completion of all envs or max steps
    max_steps = 5000 # safety net for 30-min episodes
    
    while step < max_steps:
        env_state, obsv, last_done, h_states, rng, global_done, info = eval_step(env_state, obsv, last_done, h_states, rng)
        step += 1
        
        # When an env is done, extract the metrics
        if jnp.any(global_done):
            slippage = info['agents'][0]['adj_slippage_bps'][global_done]
            total_slippage_bps.extend(slippage.tolist())
            
        if len(total_slippage_bps) >= NUM_EVAL_ENVS:
            break

    print(f"\\n✅ Evaluation Complete")
    print(f"Evaluated {len(total_slippage_bps)} episodes")
    print(f"Average VWAP Slippage: {jnp.mean(jnp.array(total_slippage_bps)):.4f} bps")

if __name__ == "__main__":
    main()
