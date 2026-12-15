import orbax.checkpoint as oxcp
import os

ckpt_dir = "/home/mango/capstone/AI-Capstone-2026/JaxMARL-HFT/checkpoints/MARLCheckpoints/v4_Exec_FixedQuantsComplex_Ablations/dummy-eo93knnq"
manager = oxcp.CheckpointManager(
    ckpt_dir,
    item_names=('default',),
    item_handlers={'default': oxcp.PyTreeCheckpointHandler()}
)
ckpt = manager.restore(38)

print("Loaded checkpoint keys:", ckpt.keys() if isinstance(ckpt, dict) else type(ckpt))
print("Model keys inside:", ckpt['model'].keys() if isinstance(ckpt, dict) and 'model' in ckpt else 'No model')

