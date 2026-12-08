JOB_TEMPLATE = """\
# Only vram and one of notebook / command are required. Run "saig-job check" to validate.
notebook: train.ipynb        # runs the notebook top to bottom
# command: python train.py   # or run a command instead
vram: 4
# name: my-train          # default is the folder name
# cpus: 1
# mem: 6                  # GB
# timeout: 4h             # 30m, 4h, 90s
# mounts: ["datasets:/data:ro"]
# env: {WANDB_MODE: offline}
"""
