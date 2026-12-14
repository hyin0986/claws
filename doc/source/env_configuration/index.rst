Environment Configuration
=========================

The ``claws`` application uses environment variables to configure the
device connection, Rogue streaming interfaces, ZeroMQ communication,
EPICS IOC, and abort dump handling.

The default configuration is stored in a ``dotenv`` file located at
``src/claws/resources/dotenvs/default_cfg.env``. It's content can be dumped
with ``claws_dump_dotenv``.

At startup, the application loads this file and adds any environment
variables that are not already defined. Existing environment variables
are preserved and are **not overwritten** by the values in the
configuration file.

Environment variables can be set or overridden manually before starting
the application. For example:

.. code-block:: console

   $ IOC_PREFIX="CLAWS:IR" claws_ioc
   # Overrides the default IOC prefix with "CLAWS:IR".

   $ export ROGUE_DEVICE_HOST="10.0.0.2"
   $ claws_server
   # Connects to the Red Pitaya at 10.0.0.2.

   $ claws_ioc --ioc_prefix "CLAWS:IR"
   # command line args are also supported, -h for more details.

Alternatively, you can create a copy of the default ``dotenv`` file,
modify its values, and export the variables before starting the
applications:

.. code-block:: console

   $ set -a; source [modified dotenv file]; set +a

.. note::

  Docker compose or systemd service can be configured to load a specialized
  ``dotenv`` file.

The following sections describe the available configuration variables.


Device Settings
---------------

Configuration of the Red Pitaya device and its data acquisition
parameters.

* ``DEVICE_ADCS``: Number of ADC channels used by the application
  (default: ``2``).
* ``DEVICE_MEM_MAP_OFFSET``: Base address offset of the device memory-mapped
  register space (default: ``0x40000000``).
* ``DEVICE_MAX_BUFFER_SIZE``: Maximum buffer size used for device data
  transfers (default: ``0x4000``).
* ``DEVICE_SAMPLE_RATE_HZ``: ADC sampling frequency in Hz
  (default: ``125000000``, or 125 MHz).


Rogue Streaming Ports and Hosts
-------------------------------

Configuration of the TCP connections between the Rogue application and
the Red Pitaya, as well as the default ZeroMQ server endpoint.

* ``ROGUE_MEM_MAP_PORT``: TCP port used for memory-mapped register access
  (default: ``9000``).
* ``ROGUE_ADC_BASE_PORT``: Base TCP port for the ADC streaming interfaces
  (default: ``10000``). Each ADC stream uses consecutive TCP ports,
  starting at ``ROGUE_ADC_BASE_PORT + 2 * ADC``, where ``ADC`` is the
  zero-based ADC index in the range ``[0, DEVICE_ADCS)``.
* ``ROGUE_DEVICE_HOST``: Hostname or IP address of the Red Pitaya device
  (default: ``10.0.123.100``).
* ``ROGUE_DEFAULT_ZMQ_BASE_PORT``: Base TCP port used by the Rogue ZeroMQ
  server (default: ``9099``). The JSON and binary endpoints use this port
  and the following port (``ROGUE_DEFAULT_ZMQ_BASE_PORT + 1``), respectively.
* ``ROGUE_DEFAULT_ZMQ_HOST``: Network interface address used by the ZeroMQ
  server (default: ``localhost``).
* ``ROGUE_ROOT_NAME``: Name of the root node in the Rogue device tree
  (default: ``claws``).
* ``ROGUE_TIMEOUT``: Maximum time in seconds to wait for a device
  communication response (default: ``1.0``).


ZeroMQ Client Configuration
---------------------------

Configuration of the ZeroMQ clients used to communicate with the Rogue
server.

* ``ZMQ_CLIENT_MAX_CONSECUTIVE_FAILURES``: Maximum number of consecutive
  communication failures tolerated before the client is considered
  disconnected (default: ``5``).


IOC Configuration
-----------------

Configuration of the EPICS V3 SoftIOC, including its process variable
namespace and startup output.

* ``IOC_PREFIX``: Prefix applied to all EPICS process variable names
  (default: ``CLAWS``).
* ``IOC_PRINT_PV_NAMES``: Whether to print all registered EPICS process
  variable names during IOC startup (default: ``true``).


Abort Dump Configuration
------------------------

Configuration of the diagnostic dump files generated when a beam abort
is detected.

* ``DUMP_PREFIX``: Prefix used for generated dump filenames
  (default: ``claws``).
* ``DUMP_DIRECTORY``: Directory in which abort dump files are stored
  (default: ``${HOME}/dump``).
* ``DUMP_FILE_DATE_FORMAT``: ``strftime`` format used to generate the
  timestamp in dump filenames (default: ``%Y-%m-%dT%H-%M-%S-%f%z``).
* ``DUMP_FILE_TIMEZONE``: Timezone used when generating dump timestamps
  (default: ``Asia/Tokyo``).
* ``DUMP_FILE_COMPRESSED``: Whether to compress dump files using XZ with
  CRC64 integrity checking (default: ``true``).
