.. _install.index.setup_environment:

Setup Environment
=================

This section describes how to Setup the software environment for
``claws``, including the required dependencies and Python packages.
It covers both development and deployment installations, using
Miniforge and Conda to manage the hardware-related dependencies.


.. _install.index.setup_environment.install_miniforge:

Install Miniforge
-----------------

``Miniforge`` is a lightweight, community-maintained installer for the
Conda and Mamba package managers. It is preconfigured to use the free
and open-source ``conda-forge`` channel by default.

The ``rogue`` package is distributed through ``conda-forge``. Therefore,
Miniforge is required to install the hardware-related dependencies.

To install Miniforge, download and run the installer:

.. code-block:: bash

   wget -O Miniforge3.sh \
       "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
   bash Miniforge3.sh

The default installation location is ``${HOME}/miniforge3``.

To initialize Conda in the current shell session, run:

.. code-block:: bash

   source "${HOME}/miniforge3/etc/profile.d/conda.sh"


.. _install.index.setup_environment.create_a_conda_environment:

Create a Conda Environment
--------------------------

The repository provides an ``environment.yml`` file defining the
``claws_env`` environment and its required dependencies.

The environment uses the following package channels:

- ``tidair-tag``: Provides ``rogue``.
- ``conda-forge``: Provides the remaining dependencies.

The main hardware-related dependencies are:

- ``rogue``
- ``surf``

To create the Conda environment, run:

.. code-block:: bash

   PIP_NO_BUILD_ISOLATION=0 conda env create -f environment.yml

The ``PIP_NO_BUILD_ISOLATION=0`` setting is required by ``surf``.

Once the environment has been created, activate it using:

.. code-block:: bash

   conda activate claws_env

To deactivate the environment, run:

.. code-block:: bash

   conda deactivate

.. note::

   Installing ``surf`` directly through ``pyproject.toml`` is also
   possible, but requires additional packages and installation
   arguments (e.g. ``GitPython`` and ``--no-build-isolation``).


.. _install.index.setup_environment.setup_python_virtual_environment:

Setup the Python Virtual Environment and Development Dependencies
-----------------------------------------------------------------

Most graphical editors use Python virtual environments (``venv``) to
manage project dependencies and language server configurations.

To create a Python virtual environment on top of ``claws_env``, first
activate the Conda environment if it is not already active:

.. code-block:: bash

   source "${HOME}/miniforge3/etc/profile.d/conda.sh"
   conda activate claws_env

Create a Python virtual environment with access to the packages
installed in the Conda environment:

.. code-block:: bash

   python3 -m venv --system-site-packages .venv

For development, the ``.venv`` directory can be created directly in
the repository root.

The resulting virtual environment uses the Python interpreter and
system packages provided by ``claws_env``. Additional Python packages
installed through ``pip`` are isolated within ``.venv``.

After creating the virtual environment, deactivate the Conda
environment:

.. code-block:: bash

   conda deactivate

To activate the Python virtual environment, run:

.. code-block:: bash

   source .venv/bin/activate

To deactivate it, run:

.. code-block:: bash

   deactivate

The virtual environment can be removed by simply deleting the
``.venv`` directory:

.. code-block:: bash

   rm -rf .venv

.. note::

   Since ``.venv`` is created with ``--system-site-packages``, it
   retains access to the packages installed in the underlying Conda
   environment.

   You no longer need to manually initialize Conda and activate
   ``claws_env`` every time you activate ``.venv``.


.. _install.index.setup_environment.setup_claws_package:

Setup the ``claws`` Python Package
----------------------------------

Creating the ``claws_env`` Conda environment is required for both
development and deployment. The difference is in how the ``claws``
Python package itself is installed.

**Deployment**

For deployment, install the package directly from the Git repository:

.. code-block:: bash

   pip install git+<repository-url>

**Development**

For development, navigate to the repository root and activate the
Python virtual environment:

.. code-block:: bash

   source .venv/bin/activate

Install the package in editable mode, including the development
dependencies:

.. code-block:: bash

   pip install -e ".[dev]"

The ``-e`` option installs the package in editable mode by linking it
to the source directory. Consequently, changes to the source code do
not require reinstalling the package.

The ``[dev]`` extra specifies additional development dependencies,
such as:

- ``ruff`` - code linting and formatting
- ``mypy`` - static type checking
- ``sphinx`` - documentation generation
- ``pytest`` - automated testing


.. _install.index.setup_environment.command_line_entry_points:

Command-Line Entry Points
-------------------------

The following command-line entry points are available after installation:

- ``claws_server`` - starts the ZeroMQ (ZMQ) server.
- ``claws_pydm`` - starts the PyDM graphical interface.
- ``claws_ioc`` - starts the EPICS IOC
- ``claws_dump_dotenv`` - dumps the default ``dotenv``

For example, to start the ZMQ server:

.. code-block:: console

   (.venv) $ claws_server
   Rogue/pyrogue version v6.16.0. [https://github.com/slaclab/rogue](https://github.com/slaclab/rogue)
   Start: Started zmqServer on ports 9099-9101
       To start a gui: python -m pyrogue gui --server='localhost:9099'
       To use a virtual client: client = pyrogue.interfaces.VirtualClient(addr='localhost', port=9099)
   Running. Hit ctrl-c or send SIGTERM to exit.
