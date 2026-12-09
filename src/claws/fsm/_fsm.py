"""Generic asynchronous finite-state machine implementation.

This module defines the interfaces and enumerations required to implement
an asynchronous finite-state machine (FSM).

The FSM consists of state and request implementations that encapsulate
state-specific behaviour and transition logic. The generic configuration
type allows different FSM implementations to share a common configuration
interface.

The FSM controller delegates execution to the current state and request
processing to the corresponding request implementation. State transitions
are represented by returning the next state instance.

Notes
-----
The actual state transition rules and state-specific behaviour are defined
by concrete implementations of the :class:`State` and :class:`Request`
protocols.

All exceptions arising during state execution or request processing must
be caught and handled by the corresponding state implementation. State
implementations are responsible for handling errors and transitioning
the FSM to an appropriate state, typically :attr:`StateEnum.ERROR`.
Exceptions should not propagate through the FSM controller.
"""

from typing import Protocol

from claws.definitions import StateEnum


class State[StateCfgType](Protocol):
    """Protocol defining the interface of an FSM state.

    Parameters
    ----------
    StateCfgType
        Type of the static configuration shared between FSM states.
    """

    async def run(self) -> "State[StateCfgType]":
        """Execute the state-specific behaviour.

        Returns
        -------
        State[StateCfgType]
            The next state of the FSM.
        """
        ...

    def get_enum(self) -> StateEnum:
        """Return the enumeration identifying this state.

        Returns
        -------
        StateEnum
            Identifier of the current state.
        """
        ...

    def get_cfg(self) -> StateCfgType:
        """Return the static configuration associated with this state.

        The configuration contains state-independent settings such as
        register addresses, default values, and initialization parameters.

        Returns
        -------
        StateCfgType
            Static state configuration.
        """
        ...


class Request[T](Protocol):
    """Protocol defining the interface of an FSM request.

    Parameters
    ----------
    T
        Type of the configuration shared between FSM states.
    """

    async def process(self, state: State[T]) -> State[T]:
        """Process the request against the current state.

        Parameters
        ----------
        state
            Current FSM state.

        Returns
        -------
        State[T]
            Resulting FSM state.

        Notes
        -----
        Implementations are responsible for validating whether the
        requested transition is permitted.
        """
        ...


class FSM[T]:
    """Generic asynchronous finite-state machine controller.

    The FSM maintains a reference to its current state and delegates
    state execution and request processing to the corresponding
    implementations.

    Parameters
    ----------
    state
        Initial state of the FSM.

    Attributes
    ----------
    _state : State[T]
        Current state instance.
    """

    __slots__ = ["_state"]

    def __init__(self, state: State[T]) -> None:
        """Initialize the FSM with its initial state.

        Parameters
        ----------
        state
            Initial state of the FSM.
        """
        self._state = state

    def current_state_enum(self) -> StateEnum:
        """Return the enumeration identifying the current state.

        Returns
        -------
        StateEnum
            Identifier of the current state.
        """
        return self._state.get_enum()

    async def run(self) -> StateEnum:
        """Execute the current state and update the FSM state.

        The current state's ``run`` method is awaited, and the FSM
        transitions to the state instance returned by that method.

        Returns
        -------
        StateEnum
            Identifier of the resulting current state.

        Notes
        -----
        All exceptions must be caught and handled by the state
        implementation. Errors should be handled by transitioning
        to an appropriate state, typically ``StateEnum.ERROR``.
        """
        self._state = await self._state.run()
        return self._state.get_enum()

    async def process(self, request: Request[T]) -> StateEnum:
        """Process a request and update the FSM state.

        The request is applied to the current state. The FSM then
        transitions to the state instance returned by the request.

        Parameters
        ----------
        request
            Request to process.

        Returns
        -------
        StateEnum
            Identifier of the resulting current state.

        Notes
        -----
        All exceptions must be caught and handled by the corresponding
        state implementation. Errors should be handled by transitioning
        to an appropriate state, typically ``StateEnum.ERROR
        """
        self._state = await request.process(self._state)
        return self._state.get_enum()
