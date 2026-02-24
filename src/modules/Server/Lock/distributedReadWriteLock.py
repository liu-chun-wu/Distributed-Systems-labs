# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 30 January 2015
#
# Copyright 2012-2015 Linkoping University
# -----------------------------------------------------------------------------
"""Class implementing a distributed version of ReadWriteLock."""

import threading
from . import readWriteLock


class DistributedReadWriteLock(readWriteLock.ReadWriteLock):
    """Distributed version of ReadWriteLock."""
    """    
    Idea:
      - Local concurrency (multiple client threads on the same peer) is handled
        by the normal ReadWriteLock.
      - Global/distributed concurrency (writes replicated across peers) is handled
        by a DistributedLock (token-based mutual exclusion from Lab4).

    Policy used by Lab5:
      - read-any: reads only need local synchronization (read lock).
      - write-all: writes must obtain a distributed mutex while propagating updates.
    """

    def __init__(self, distributed_lock):
        # Initialize the local readers-writers lock state.
        readWriteLock.ReadWriteLock.__init__(self)

        # Create a distributed lock
        # A distributed mutual exclusion lock shared among all peers.
        # It is used ONLY for write operations (global critical section).
        self.distributed_lock = distributed_lock

    # Public methods

    def write_acquire(self):
        """Acquire the rights to write into the database.

        Override the write_acquire method to include obtaining access
        to the rest of the peers.

        """

        # 1) Obtain distributed mutual exclusion FIRST.
        #    This ensures only one peer at a time is allowed to perform
        #    the write + replication critical section system-wide.
        self.distributed_lock.acquire()

        # 2) After the distributed lock is held, obtain the local writer lock.
        #    This blocks local readers/writers on this peer during the write.
        try:
            readWriteLock.ReadWriteLock.write_acquire(self)
        except Exception:
            # Defensive: if local acquisition fails, release the distributed lock
            # to avoid holding the token forever.
            try:
                self.distributed_lock.release()
            finally:
                raise

    def write_release(self):
        """Release the rights to write into the database.

        Override the write_release method to include releasing access
        to the rest of the peers.

        """

        # Always release the distributed lock even if something unexpected happens.
        try:
            # 1) Release local writer lock (unblock local readers/writers).
            readWriteLock.ReadWriteLock.write_release(self)
        finally:
            # 2) Release distributed lock (allow other peers to write).
            self.distributed_lock.release()

    def write_acquire_local(self):
        readWriteLock.ReadWriteLock.write_acquire(self)

    def write_release_local(self):
        readWriteLock.ReadWriteLock.write_release(self)
