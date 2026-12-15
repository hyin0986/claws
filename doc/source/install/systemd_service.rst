.. _install.systemd_service.systemd_service:

Systemd Service
===============

To run the EPICS IOC, two programs must be started:

- :ref:`claws_server <install.installed_executables.claws_server>`
- :ref:`claws_ioc <install.installed_executables.claws_ioc>`

The ``claws`` system is intended to be deployed at three different locations:

- ``IR``: Interaction Region
- ``D7`` and ``D8``: Close to the corresponding abort masters.

The following two files provide the systemd service definitions:

- :download:`claws_server@.service <claws_server@.service>`
- :download:`claws_ioc@.service <claws_ioc@.service>`

Follow the steps below to configure the services.

Create a system group named ``claws`` with GID ``8001`` and a system
user named ``claws`` with UID ``8001``, no login shell, and a home
directory at ``/opt/claws``. The ``%h`` specifier in the service files
will resolve to this directory.

.. code-block:: bash

    sudo groupadd --system --gid 8001 claws
    sudo useradd --uid 8001 --gid 8001 --home-dir /opt/claws \
        --create-home --shell /usr/sbin/nologin claws

.. note::

    The user and group IDs (UID/GID) ``8001`` must be used consistently
    across all installations to ensure correct read/write permissions
    on network drives, Docker images, and other shared resources.

Make the home directory accessible to members of the ``claws`` group:

.. code-block:: bash

    sudo chmod o-rwx /opt/claws
    sudo chmod g+rwS /opt/claws
    sudo setfacl -R -m g:claws:rwX,d:g:claws:rwX /opt/claws

Use the ``claws`` user to set up the software environment. See
:ref:`Setup Environment <install.index.setup_environment>` for details.

To obtain a shell as the ``claws`` user, run:

.. code-block:: bash

    sudo -u claws /bin/bash