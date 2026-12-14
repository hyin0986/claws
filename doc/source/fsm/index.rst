Finite State Machine
====================

The finite state machine (FSM) is primarily responsible for sequencing
operations and indicating the operational state and readiness of the beam
monitoring system.

The following diagram illustrates the FSM states and transitions:

.. mermaid::

   stateDiagram-v2
       direction TB

       classDef StableState stroke:green
       classDef TransitionState stroke:orange,font-style:italic
       classDef ErrorState stroke:red
       classDef TerminateState stroke:black

       [*] --> IDLE: Initialize IOC / Read subscribed registers

       IDLE --> CONFIGURING: CONFIGURE
       CONFIGURING --> READY: Configuration successful

       READY --> STARTING: START
       STARTING --> RUNNING: Startup successful
       READY --> ABORTING: ABORT

       RUNNING --> STOPPING: STOP
       STOPPING --> READY: Shutdown complete
       RUNNING --> ABORTING: ABORT

       ERROR --> ABORTING: ABORT
       ABORTING --> IDLE: Reset to IDLE

       state "Any State" as ANY_STATE
       ANY_STATE --> EXITING: EXIT
       ANY_STATE --> ERROR: Unrecoverable Error

       EXITING --> EXITED: Clean-up completed
       EXITED --> [*]: Terminate IOC / systemd restart

       class IDLE, READY, RUNNING StableState
       class CONFIGURING, STARTING, STOPPING, ABORTING, EXITING TransitionState
       class EXITED TerminateState
       class ERROR ErrorState

Before entering the ``IDLE`` state, all subscribed registers are read out to
populate the corresponding EPICS PVs with their current values. The ``IDLE``
state itself does not perform any additional tasks.

.. warning::

   Communication failures during startup are treated as fatal errors and cause
   the program to terminate. The system enters the ``IDLE`` state only after
   successful initialization.


CONFIGURING
-----------

Upon receiving a ``CONFIGURE`` request, the FSM transitions from ``IDLE`` to
``CONFIGURING``.

In this state, the configuration PVs (e.g. trigger thresholds and
time-over-threshold settings) are read out, and their values are transferred
to the Red Pitaya device.

If the configuration is successful, the FSM transitions to ``READY``.


READY
-----

The ``READY`` state allows the configuration to be tested without enabling
beam aborts.

In this state, the system periodically checks the timestamp provided by the
ZeroMQ server to verify that communication is still active. If no timestamp
update is received for at least 5 seconds, the FSM transitions to ``ERROR``.


RUNNING
-------

Upon receiving a ``START`` request, the FSM transitions from ``READY`` to
``STARTING``.

During this transition, the following operations are performed:

* Write access to configuration PVs is disabled.
* The current configuration PV values are read out and transferred to the
  Red Pitaya device.
* Abort dump readout is enabled.
* The beam abort output is enabled (requires firmware support).

Once all operations have completed successfully, the FSM transitions to
``RUNNING``.

In the ``RUNNING`` state:

* The system continues to monitor the ZeroMQ server timestamp and checks for
  communication timeouts, as in the ``READY`` state.
* ADC waveforms are monitored. When updated waveforms from all ADCs have been
  received, the corresponding waveform data and configuration are collected
  and written to a file.


STOPPING
--------

Upon receiving a ``STOP`` request, the FSM transitions from ``RUNNING`` to
``STOPPING`` and subsequently returns to ``READY``.

During this transition, the beam abort output is disabled.


ERROR
-----

If an unrecoverable error occurs, the FSM transitions to ``ERROR``.

The error state can be acknowledged by issuing an ``ABORT`` request. This moves
the FSM to ``ABORTING``, where the system performs a reset before returning
to ``IDLE``.

The ``ABORT`` request is also available in the ``READY`` and ``RUNNING`` states.


ABORTING
--------

The ``ABORTING`` state is entered upon receiving an ``ABORT`` request. Its
primary purpose is to perform a general reset of the monitoring system,
including the necessary cleanup operations, before returning the FSM to
``IDLE``.


Termination
-----------

A special ``EXIT`` request terminates the EPICS IOC. This mechanism is
intended to trigger an automatic restart of the IOC by systemd.

.. note::

   Software-triggered beam aborts can be implemented using the
   ``[ioc_prefix]:STATE`` PV.


Request/State Interplay
-----------------------

User-triggered state transitions are initiated through requests submitted via
the request PV.

The request PV has a special value ``PROCESSED``, which indicates that a
request has been processed. This value is set once the requested transition
has completed, regardless of whether it succeeded or failed.

The success of a transition is therefore indicated by the resulting state,
not by the request PV. For example, after a ``START`` request, the resulting
state can be either ``RUNNING`` (success) or ``ERROR`` (failure).

While a request is being processed, the request PV
is not available for new requests. Any additional requests submitted during
this period are ignored. Once the current request has been processed, the
request PV is set to ``PROCESSED`` and can accept a new request.

The following sequence diagram illustrates the interaction between the
request and state PVs, including concurrent requests from multiple users:

.. mermaid::

  sequenceDiagram
       actor user_a as User A
       actor user_b as User B
       participant Request as Request PV
       participant State as State PV

       user_a ->> Request: START
       Request ->> State: Transition request
       activate State
       State ->> State: Perform transition

       user_b ->> Request: ABORT
       Note over Request,State: Ignored<br>Request != PROCESSED

       State ->> State: Set RUNNING or ERROR
       State -->> Request: Transition completed
       deactivate State

       Request -->> user_a: PROCESSED
       Request -->> user_b: PROCESSED

       user_a ->> State: Read resulting state
       State -->> user_a: Current state

       user_b ->> State: Read resulting state
       State -->> user_b: Current state
