.. _install.clone_repository.git_and_submodules:

Git and Submodules
==================

1. Set up SSH key authentication for ``github.com``.
2. Clone the repository recursively, including all Git submodules:

   .. code-block:: bash

      git clone --recursive git@github.com:hyin0986/claws.git

The repository is cloned into the ``claws`` directory. External dependencies
managed as Git submodules are located in ``claws/external``.

.. note::

   Unless stated otherwise, all commands are expected to be executed
   from the repository root directory (``claws``).
