.. _install.installed_executables.installed_executables:

Installed Executables
=====================

The ``claws`` package provides the following command-line executables:

1. ``claws_server`` - Starts the Rogue/ZeroMQ server and connects to the
   Red Pitaya device.
2. ``claws_pydm`` - Starts the PyDM graphical user interface for expert
   monitoring and control.
3. ``claws_ioc`` - Starts the EPICS V3 IOC, providing the EPICS interface
   and system state machine.


.. _install.installed_executables.claws_server:

claws_server
------------

The ``claws_server`` executable starts the main Rogue application,
establishes communication with the Red Pitaya via TCP, and provides
monitoring and control through a dedicated ZeroMQ server.

To display the available command-line options, run:

.. code-block:: console

   $ claws_server -h
   usage: claws_server [-h] [--zmq_host ZMQ_HOST] [--zmq_base_port ZMQ_BASE_PORT]
                       [--device_host DEVICE_HOST] [--device_mem_port DEVICE_MEM_PORT]
                       [--device_adc_base_port DEVICE_ADC_BASE_PORT]
                       [--root_name ROOT_NAME] [--root_timeout ROOT_TIMEOUT]
                       [--dump_variables DUMP_VARIABLES]

   claws_server connects to the Red Pitaya via the TCP socket and provides
   monitoring and control over a dedicated ZeroMQ server.

   options:
     -h, --help            show this help message and exit
     --dump_variables DUMP_VARIABLES
                           Dump all variables to the specified path.
                           Default: None.

   ZMQ:
     Connection settings for the Rogue ZMQ server. The server provides the
     device tree through two TCP endpoints:
       - JSON protocol: <zmq_host>:<zmq_base_port>
       - Binary protocol: <zmq_host>:<zmq_base_port + 1>

     --zmq_host ZMQ_HOST   Hostname or IP address of the ZMQ server
                           (default: 0.0.0.0).
     --zmq_base_port ZMQ_BASE_PORT
                           TCP port for the JSON endpoint. The binary endpoint
                           uses the next port (default: 9099).

   Device:
     Connection settings for the Red Pitaya device. DMA registers are accessed
     through the AXI memory-mapped TCP interface. The two ADC data streams are
     accessed through separate AXI stream TCP interfaces.

     --device_host DEVICE_HOST
                           Hostname or IP address of the Red Pitaya
                           (default: 10.0.123.100).
     --device_mem_port DEVICE_MEM_PORT
                           TCP port for AXI memory-mapped register access
                           (default: 9000).
     --device_adc_base_port DEVICE_ADC_BASE_PORT
                           Base TCP port for the ADC streams. The second stream
                           uses the port at base + 2 (default: 10000).

   Device Tree:
     Configuration of the Rogue device tree root node and communication timeout.

     --root_name ROOT_NAME
                           Name of the device tree root node, also used as
                           the ZMQ path prefix (default: 'claws').
     --root_timeout ROOT_TIMEOUT
                           Maximum time in seconds to wait for a device
                           communication response (default: 1.00).


.. _install.installed_executables.claws_pydm:

claws_pydm
----------

The ``claws_pydm`` executable starts the PyDM graphical user interface
and connects to the Rogue ZeroMQ server. It provides access to the
device tree for monitoring and configuration, as well as waveform
visualization.

To display the available command-line options, run:

.. code-block:: console

   $ claws_pydm -h
   usage: claws_pydm [-h] [--zmq_host ZMQ_HOST] [--zmq_base_port ZMQ_BASE_PORT]

   claws_pydm connects to the ZeroMQ server. It exposes the device tree
   and waveform plots through the PyDM GUI.

   options:
     -h, --help            show this help message and exit

   ZMQ:
     Connection settings for the Rogue ZeroMQ server. The server provides
     the device tree through two TCP endpoints:
       - JSON protocol: <zmq_host>:<zmq_base_port>
       - Binary protocol: <zmq_host>:<zmq_base_port + 1>

     --zmq_host ZMQ_HOST   Hostname or IP address of the ZMQ server
                           (default: 0.0.0.0).
     --zmq_base_port ZMQ_BASE_PORT
                           TCP port for the JSON endpoint. The binary endpoint
                           uses the next port (default: 9099).


.. _install.installed_executables.claws_ioc:

claws_ioc
---------

The ``claws_ioc`` executable starts the EPICS V3/V4 SoftIOC and connects
to the Rogue ZeroMQ server. It monitors device data and status updates
and manages system configuration and control through a finite state
machine (FSM).

Upon a beam abort, ADC waveforms from both beams are captured and
saved to dump files in YAML format. Optionally, the dump files can be
compressed using XZ compression with CRC64 integrity checking.

To display the available command-line options, run:

.. code-block:: console

   $ claws_ioc -h
   usage: claws_ioc [-h] [--ioc_prefix IOC_PREFIX]
                    [--ioc_print_pv_names IOC_PRINT_PV_NAMES]
                    [--zmq_host ZMQ_HOST] [--zmq_base_port ZMQ_BASE_PORT]
                    [--root_name ROOT_NAME] [--root_timeout ROOT_TIMEOUT]
                    [--dump_prefix DUMP_PREFIX]
                    [--dump_directory DUMP_DIRECTORY]
                    [--dump_file_date_format DUMP_FILE_DATE_FORMAT]
                    [--dump_file_timezone DUMP_FILE_TIMEZONE]
                    [--dump_compressed DUMP_COMPRESSED]

   The IOC connects to the ZeroMQ server and monitors device data and
   status updates. It manages system configuration and control through
   a finite state machine. Upon a beam abort, ADC waveforms from both
   beams are captured and saved to a dump file.

   options:
     -h, --help            show this help message and exit

   IOC:
     Configuration of the EPICS SoftIOC, including its PV namespace
     and startup output.

     --ioc_prefix IOC_PREFIX
                           Prefix applied to all EPICS process variable
                           names (default: 'CLAWS').
     --ioc_print_pv_names IOC_PRINT_PV_NAMES
                           Print all registered EPICS PV names during
                           IOC startup (default: True).

   ZMQ:
     Connection settings for the Rogue ZeroMQ server. The server
     provides the device tree through two TCP endpoints:
       - JSON protocol: <zmq_host>:<zmq_base_port>
       - Binary protocol: <zmq_host>:<zmq_base_port + 1>

     --zmq_host ZMQ_HOST   Hostname or IP address of the ZMQ server
                           (default: 0.0.0.0).
     --zmq_base_port ZMQ_BASE_PORT
                           TCP port for the JSON endpoint. The binary
                           endpoint uses the next port (default: 9099).

   Device Tree:
     Configuration of the Rogue device tree root node and communication
     timeout.

     --root_name ROOT_NAME
                           Name of the device tree root node, also used
                           as the ZMQ path prefix (default: 'claws').
     --root_timeout ROOT_TIMEOUT
                           Maximum time in seconds to wait for a device
                           communication response (default: 1.00).

   Abort Dump:
     Configuration of the beam abort dump files. Each dump is written
     as a YAML file containing the abort data. The filename consists
     of the configured prefix, a timestamp, and the file extension.

     Compression uses XZ with CRC64 integrity checking when enabled.

     Example filename: claws_2026-12-14T17-00-48-789409+0900.yaml

     Default output directory: /home/hyin/dump

     --dump_prefix DUMP_PREFIX
                           Prefix used for generated dump filenames
                           (default: 'claws').
     --dump_directory DUMP_DIRECTORY
                           Directory in which abort dump files are stored
                           (default: '/home/hyin/dump').
     --dump_file_date_format DUMP_FILE_DATE_FORMAT
                           strftime format used to generate the timestamp
                           in dump filenames
                           (default: '%Y-%m-%dT%H-%M-%S-%f%z').
     --dump_file_timezone DUMP_FILE_TIMEZONE
                           Timezone used when generating timestamps in
                           dump filenames (default: 'Asia/Tokyo').
     --dump_compressed DUMP_COMPRESSED
                           Compress dump files using XZ with CRC64
                           integrity checking (default: False).
