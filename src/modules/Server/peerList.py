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

        # 1) Ask Name Service for the peers of the same type/namespace.
        #    NOTE: This may involve network communication.
        try:
            # orb.Peer (owner) has self.name_service and self.type from Lab2.
            # Name service returns a dict: {peer_id: (host, port), ...}
            discovered = self.owner.name_service.require_all(self.owner.type)
            # Normalize discovered to a dict: {peer_id: address_tuple}
            if isinstance(discovered, dict):
                peers_dict = discovered
            elif isinstance(discovered, list):
                peers_dict = {}
                for item in discovered:
                    # Case 1: list of (pid, addr)
                    if isinstance(item, (tuple, list)) and len(item) == 2:
                        pid, paddr = item
                        peers_dict[pid] = paddr
                    else:
                        # Case 2: list of peer_ids only (need another lookup step; ignore for now)
                        # If your NS returns only ids, we can extend this after you show the actual list content.
                        pass
            else:
                peers_dict = {}

        except Exception as e:
            # Requirement: stay alive even if remote invocation fails.
            print(f"[initialize] Failed to fetch peers from name service: {e}")
            discovered = {}

        # 2) Decide which peers to add (lower-id rule) and build stubs locally.
        #    IMPORTANT: Do NOT do remote calls while holding the lock.
        to_notify = []  # list of (peer_id, stub) that we will notify later

        self.lock.acquire()
        try:
            for pid, paddr in peers_dict.items():
                # Skip myself if name service includes me for some reason
                if pid == self.owner.id:
                    continue

                # Lower-id rule to reduce risk of mutual initialization deadlocks
                if pid < self.owner.id and pid not in self.peers:
                    self.peers[pid] = orb.Stub(paddr)
                    to_notify.append((pid, self.peers[pid]))
        finally:
            self.lock.release()

        # 3) Notify existing peers (remote calls, done WITHOUT holding the lock).
        #    This tells them to add "me" into their peer list.
        for pid, stub in to_notify:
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
