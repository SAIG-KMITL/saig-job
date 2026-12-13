# Words used here

Back to [README](../README.md).

| Word | Meaning |
|---|---|
| **GPU** | Graphics card. Very fast at the math used in AI, so training runs on it. |
| **VRAM** | The GPU's own memory, in GB. Every job needs some; the card has a fixed amount. |
| **Job** | One command you want to run on the GPU, plus its settings. |
| **Queue** | The waiting line of jobs. |
| **job.yaml** | A small text file that describes your job. YAML is a simple `key: value` format. See [job.yaml explained](job-yaml.md). |
| **Notebook (.ipynb)** | A Jupyter file with code cells and their outputs. saig-job runs it top to bottom with `notebook:` in job.yaml. |
| **Container** | A closed box your job runs in. It has its own system files, so jobs can't break the server or each other. |
| **Docker** | The program that makes and runs containers. |
| **Image** | The starting system inside a container (for example Python 3.12 already installed). |
| **Mount** | Making a server folder visible inside the container. |
| **Daemon** | A program that runs in the background all the time. Here it is `saig-jobd`. |
| **Inference** | Using an already trained AI model (for example a chat service). This server pauses it while jobs run. |
| **Fair share** | The rule that decides whose job goes next: whoever used the GPU least lately. |
| **Exit code** | A number a program gives when it ends. 0 means it worked; anything else means an error. |
| **stdout / stderr** | The two output streams of a program: normal output and messages/errors. |
| **Self-hosted runner** | A GitHub program on the server that asks GitHub for work, such as installing updates. See [Auto update](auto-update.md). |
