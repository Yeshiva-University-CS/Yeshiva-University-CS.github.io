import jax
from gymnax_exchange.jaxob.config_io import load_config_from_file
from gymnax_exchange.jaxrl.MARL.ippo_rnn_JAXMARL import create_agent_configs
from gymnax_exchange.jaxob.jaxob_config import MultiAgentConfig, World_EnvironmentConfig
from gymnax_exchange.jaxen.marl_env import MARLEnv
import yaml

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
        timePeriod=str(config["TimePeriod"]),
        **{k: v for k, v in config["world_config"].items() if hasattr(World_EnvironmentConfig(), k) and k not in ["seed", "timePeriod"]}
    )
)
env = MARLEnv(key=jax.random.PRNGKey(0), multi_agent_config=eval_ma_config)
rng = jax.random.PRNGKey(42)
obsv, env_state = jax.vmap(env.reset, in_axes=(0, None))(jax.random.split(rng, 2), env.default_params)
print(dir(env_state))
