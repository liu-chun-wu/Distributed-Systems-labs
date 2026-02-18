# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 31 July 2013
#
# Copyright 2012 Linkoping University
# -----------------------------------------------------------------------------
"""Package for handling a list of objects of the same type as a given one."""

import threading
from Common import orb
"""References 
- getattr() (dynamic attribute/method lookup used by stub/proxy)
  https://www.w3schools.com/python/ref_func_getattr.asp

- hasattr() (optional: guard before calling a method)
  https://www.w3schools.com/python/ref_func_hasattr.asp

- isinstance() (check list vs dict before using .items())
  https://www.w3schools.com/python/ref_func_isinstance.asp

- Built-in exceptions list (e.g., AttributeError)
  https://www.w3schools.com/python/python_ref_exceptions.asp

- JSON (marshalling/unmarshalling request/reply payloads)
  https://www.w3schools.com/python/python_json.asp

- json module reference
  https://www.w3schools.com/python/ref_module_json.asp

- socket module reference (TCP connections used by RMI)
  https://www.w3schools.com/python/ref_module_socket.asp

- threading module reference (Thread / Lock / Condition patterns)
  https://www.w3schools.com/python/ref_module_threading.asp
"""


class PeerList(object):
    """Class that builds a list of objects of the same type as this one."""

    def __init__(self, owner):
        self.owner = owner
        self.lock = threading.Condition()
        self.peers = {}

    # Public methods

    def initialize(self):
        """Populates the list of existing peers and registers the current
        peer at each of the discovered peers.

        It only adds the peers with lower ids than this one or else
        deadlocks may occur. This method must be called after the owner
        object has been registered with the name service.
        """

        # 1) Ask Name Service for the peers of the specific object type.
        discovered = {}
        try:
            # orb.Peer (owner) has self.name_service and self.type from Lab2.
            # Name service returns a list of pairs
            """Example of what name service returns:
            discovered = [
                [320, ['tlvm-4-1-4.ad.liu.se', 45630]],
                [321, ['tlvm-4-1-4.ad.liu.se', 40680]],
            ]
            """
            discovered = self.owner.name_service.require_all(self.owner.type)
        except Exception as e:
            # Requirement: stay alive even if remote invocation fails.
            print(f"[initialize] Failed to fetch peers from name service: {e}")

        # 2) Add peers locally (under lock) and notify them (RMI) in the SAME loop.
        #    IMPORTANT: Never perform remote calls while holding the lock.
        for pid, paddr in discovered:
            # Skip myself if name service includes me for some reason
            if pid == self.owner.id:
                continue

            # Lower-id rule (keep it, as required by the lab text)
            if pid >= self.owner.id:
                continue

            # --- lock: only protect local shared state (self.peers) ---
            self.lock.acquire()
            try:
                if pid not in self.peers:
                    self.peers[pid] = orb.Stub(paddr)
                stub = self.peers[pid]
            except Exception as e:
                # Handle local exceptions INSIDE the lock scope as TA requested,
                # but ensure we always release the lock (via finally).
                print(f"[initialize] Local update failed for peer {pid}: {e}")
                stub = None
            finally:
                self.lock.release()

            # If local update failed, skip remote notification for this pid
            if stub is None:
                continue

            # --- no lock: remote call (RMI) ---
            try:
                stub.register_peer(self.owner.id, self.owner.address)
            except Exception as e:
                # Peer might be temporarily unreachable -> ignore and continue.
                print(f"[initialize] Could not notify peer {pid}: {e}")

    def destroy(self):
        """Unregisters the current peer at all other known peers."""
        # 1) Copy stubs while holding the lock (thread-safe snapshot)
        to_notify = []

        self.lock.acquire()
        try:
            # self.peers: {peer_id: orb.Stub(address)}
            for pid, stub in self.peers.items():
                to_notify.append((pid, stub))
        except Exception as e:
            print(f"[destroy] Could not build notification list: {e}")
        finally:
            self.lock.release()

        # 2) Remote calls WITHOUT holding the lock
        for pid, stub in to_notify:
            try:
                stub.unregister_peer(self.owner.id)
            except Exception as e:
                # Requirement: peer may be unreachable; ignore and continue.
                print(f"[destroy] Could not notify peer {pid}: {e}")

    def register_peer(self, pid, paddr):
        """Register a new peer joining the network."""

        # Synchronize access to the peer list as several peers might call
        # this method in parallel.
        self.lock.acquire()
        try:
            self.peers[pid] = orb.Stub(paddr)
            print("Peer {} has joined the system.".format(pid))
        finally:
            self.lock.release()

    def unregister_peer(self, pid):
        """Unregister a peer leaving the network."""
        # Synchronize access to the peer list as several peers might call
        # this method in parallel.

        self.lock.acquire()
        try:
            if pid in self.peers:
                del self.peers[pid]
                print("Peer {} has left the system.".format(pid))
            else:
                raise Exception("No peer with id: '{}'".format(pid))
        finally:
            self.lock.release()

    def display_peers(self):
        """Display all the peers in the list."""

        self.lock.acquire()
        try:
            pids = sorted(self.peers.keys())
            print("List of peers of type '{}':".format(self.owner.type))
            for pid in pids:
                addr = self.peers[pid].address
                print("    id: {:>2}, address: {}".format(pid, addr))
        finally:
            self.lock.release()

    def peer(self, pid):
        """Return the object with the given id."""

        self.lock.acquire()
        try:
            return self.peers[pid]
        finally:
            self.lock.release()

    def get_peers(self):
        """Return all registered objects."""

        self.lock.acquire()
        try:
            return self.peers
        finally:
            self.lock.release()
