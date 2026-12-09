
# Overview

## Rough system architecture

- **On-device (Red Pitaya):**
  - Register stream: DMA-based data transfer over TCP.
  - ADC Stream 1: TCP data stream mapped to ADC 1.
  - ADC Stream 2: TCP data stream mapped to ADC 2.

- **ZMQ Server:**
  - Hosts and runs the main application.
  - Handles communication with the Red Pitaya.
  - Forwards read and write access requests between clients and the device.
  - Distributes device data and status updates to connected clients.

- **PyDM GUI (Expert Access):**
  - Connects to the ZMQ Server.
  - Provides expert-level access to the system.
  - Supports both read and write operations through the ZMQ Server.
  - Allows experts to monitor, control, and configure the system.

- **EPICS V3 Server (to be developed):**
  - Connects to the ZMQ Server.
  - Listens for device data and status updates.
  - Exposes system parameters through EPICS V3 PVs.
  - Handles system configuration and control through the ZMQ Server.

## System architecture flowchart

```mermaid
flowchart TB
    subgraph RP["Red Pitaya (On-device)"]
        REG["Register Stream<br/>DMA over TCP"]
        ADC1["ADC Stream 1<br/>TCP"]
        ADC2["ADC Stream 2<br/>TCP"]
    end

    subgraph SERVER["ZMQ Server"]
        APP["Main Application"]
        COMM["Communication Layer<br/>Read / Write Access"]
        UPD["Data and Status Updates"]
    end

    subgraph CLIENTS["Client Applications"]
        PYDM["PyDM GUI<br/>Expert Access<br/>Read / Write / Configuration"]
        EPICS["EPICS V3 Server<br/>(To be developed)"]
    end

    REG <-->|"Register Read / Write"| COMM
    ADC1 -->|"ADC Data"| COMM
    ADC2 -->|"ADC Data"| COMM

    COMM <--> APP
    APP --> UPD

    PYDM <-->|"Read / Write Commands<br/>and Updates"| APP
    UPD -->|"Data / Status Updates"| PYDM

    EPICS <-->|"Read / Write Commands<br/>and Updates"| APP
    UPD -->|"Data / Status Updates"| EPICS
```

## Communication overview

| Component | Communication | Purpose |
|---|---|---|
| Red Pitaya ↔ ZMQ Server | TCP | Register access and ADC data streaming |
| PyDM ↔ ZMQ Server | ZMQ | Expert access, monitoring, control, and configuration (read/write) |
| EPICS V3 ↔ ZMQ Server | ZMQ (to be implemented) | PV updates, monitoring, and configuration |

**Note:** The ZMQ Server acts as the central communication and control layer. PyDM provides direct expert-level read/write access through ZMQ, while the EPICS V3 server will provide a standardized EPICS interface for integration with the wider control system.

# Installation

## Git and Submodules

1. Set up SSH key authentication for `github.com`.
2. Clone the repository recursively, including all submodules:

   ```bash
   git clone --recursive git@github.com:hyin0986/claws.git
   ```

## Install Miniforge

`Miniforge` is a lightweight, community-maintained installer for the Conda and Mamba package managers. It is preconfigured to download packages exclusively from the free and open-source `conda-forge` channel by default.

`rogue` is distributed through Miniforge. To install Miniforge, run:

```bash
wget -O Miniforge3.sh "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash Miniforge3.sh
```

The default installation location is `${HOME}/miniforge3`.

To initialize Conda in your current shell session, run:

```bash
source "${HOME}/miniforge3/etc/profile.d/conda.sh"
```

### Create a Conda Environment

The repository provides an `environment.yml` file that specifies:

- **Environment name:** `claws_env`
- **Package channels:**
  - `tidair-tag` (`rouge`)
  - `conda-forge` (default)
- **Dependencies:**
  - `rogue`
  - `surf`

To create the `claws_env` Conda environment, run:

```bash
PIP_NO_BUILD_ISOLATION=0 conda env create -f environment.yml
```

The `PIP_NO_BUILD_ISOLATION=0` setting is required by `surf`.

Once the environment has been created, activate it using:

```bash
conda activate claws_env
```

To deactivate the environment, run:

```bash
conda deactivate
```

**Note:**

Installing `surf` directly through `pyproject.toml` is also possible, but requires additional packages and installation arguments (e.g., `GitPython` and `--no-build-isolation`).

### Set Up the Python Virtual Environment and Development Dependencies

Most graphical editors use Python virtual environments (`venv`) to manage project dependencies and language server configurations.

To create a Python virtual environment on top of `claws_env`, first activate the Conda environment if it is not already active:

```bash
source "${HOME}/miniforge3/etc/profile.d/conda.sh"
conda activate claws_env
```

Create a Python virtual environment with access to the packages installed in the Conda environment:

```bash
python3 -m venv --system-site-packages .venv
```

For development, you can create the `.venv` directory directly in the repository root.

The resulting virtual environment uses the Python interpreter and system packages provided by `claws_env`. Additional Python packages installed through `pip` are isolated within `.venv`.

After creating the virtual environment, you can deactivate the Conda environment:

```bash
conda deactivate
```

To activate the Python virtual environment, run:

```bash
source .venv/bin/activate
```

To deactivate it, run:

```bash
deactivate
```

The virtual environment can be removed by simply deleting the `.venv` directory:

```bash
rm -rf .venv
```

**Note:**

Once `.venv` has been created with `--system-site-packages`, activating it provides access to the packages installed in the underlying Conda environment.

You no longer need to manually run the following commands every time you activate `.venv`:

```bash
source "${HOME}/miniforge3/etc/profile.d/conda.sh"
conda activate claws_env
```


### Set Up the `claws` Python Package for Development

**Note:** Creating the `claws_env` Conda environment is required for both development and deployment. The difference is in how the `claws` Python package itself is installed.

For deployment, install the package directly from the Git repository:

```bash
pip install git+<repository-url>
```

For development, navigate to the repository root and activate the Python virtual environment:

```bash
source .venv/bin/activate
```

Install the package in editable mode, including the development dependencies:

```bash
pip install -e ".[dev]"
```

The `-e` option installs the package in editable mode by linking it to the source directory. Consequently, changes to the source code do not require reinstalling the package.

The `[dev]` extra specifies additional development dependencies, such as:

- `ruff` - code linting and formatting
- `mypy` - static type checking
- `sphinx` - documentation generation
- `pytest` - automated testing

The following command-line entry points are available after installation:

- `claws_server` - starts the ZeroMQ (ZMQ) server.
- `claws_pydm` - starts the PyDM implementation.

```console
(.venv) $ claws_server
Rogue/pyrogue version v6.16.0. https://github.com/slaclab/rogue
Start: Started zmqServer on ports 9099-9101
    To start a gui: python -m pyrogue gui --server='localhost:9099'
    To use a virtual client: client = pyrogue.interfaces.VirtualClient(addr='localhost', port=9099)
Running. Hit cntrl-c or send SIGTERM to 1179013 to exit.
```

## Implementation: EPICS IOC

The EPICS IOC is implemented using [pythonSoftIOC](https://github.com/DiamondLightSource/pythonSoftIOC), which provides both Channel Access (CA) and PV Access (PVA) interfaces.

Communication with the PyRogue ZMQ server is handled by two custom asynchronous ZMQ clients:

- **REQ client** (port 9001, binary protocol): Used to read and write configuration data.
- **SUB client** (port 9000, JSON protocol): Used to receive register updates. Binary data is not supported by the subscription interface.

The REQ client is used to write configuration settings to the Red Pitaya device. When register values change, the ZMQ server updates its local cache and distributes the changes through its PUB server. These updates are received by the SUB client and are used to:

- Update the corresponding EPICS PVs.
- Trigger abort dump readout (implementation requires further work, as the current approach may not be sufficiently safe).

Updates from the SUB client to EPICS PVs are always enabled. Configuration through EPICS and abort dump readout are coordinated by a finite state machine (FSM).

### FSM operation

Before entering the `IDLE` state, all subscribed registers are read out to populate the corresponding EPICS PVs with their current values. The `IDLE` state itself does not perform any additional tasks.

On receiving a `CONFIGURE` request, the FSM transitions to `CONFIGURING`. In this state, the configuration PVs (e.g. trigger threshold and time-over-threshold settings) are read out and their values are transferred to the Red Pitaya device. If the configuration succeeds, the FSM transitions to `READY`.

The `READY` state allows the configuration to be tested without issuing beam aborts (firmware support required).

On receiving a `START` request, the FSM transitions from `READY` to `STARTING`. In this state:

- Write access to configuration PVs is disabled.
- The current configuration PV values are read out and transferred to the Red Pitaya device.
- Abort dump readout is enabled.
- Beam abort output is enabled (firmware support required).

Once these operations complete successfully, the FSM transitions to `RUNNING`.

On receiving a `STOP` request, the FSM transitions from `RUNNING` to `STOPPING` and subsequently returns to `READY`.

If an unrecoverable error occurs, the FSM transitions to `ERROR`. The error state can be acknowledged by issuing an `ABORT` request, which moves the FSM to `ABORTING` and subsequently back to `IDLE`.


A special request `EXIT` terminates the EPICS IOC, its intended to trigger automatic restart using systemd.

Note: Software beam abort can be implemented using `[ioc_prefix]:STATE` PV.

## Abort Dump

Abort dump monitoring is enabled during the `RUNNING` state. A dump is triggered whenever all waveforms have been updated by the ZMQ PUB server.

The dump is stored as an optionally compressed YAML file containing a single `AbortDump` dataclass instance.

The dataclass contains the following entries:

- **Software version**
  - Format: `[major].[minor].[patch]`
  - For untagged versions: `.dev[number of commits since the latest tag]` is appended.
- **Timestamp** (UTC): Time at which all waveforms have been updated.
- **Trigger configuration**
- **List of threshold trigger configurations**
- **List of time-over-threshold trigger configurations**
- **List of waveforms**

# Design Desicions:

`LER|HER ACK` signal?

# Questions

- A register to enable and disable the abort output only.
- Hystresis setting for both threashold and time over threshold: Is it a release threshold?

# Missing SW Features

- "live tick" signal
- waveform downsampling + PV updates with a max. rate limitation, e.g. from 16384 data points to 512 to 1024 entries?

