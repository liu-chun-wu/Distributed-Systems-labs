# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 31 July 2013
#
# Copyright 2012 Linkoping University
# -----------------------------------------------------------------------------
"""Module for the distributed mutual exclusion implementation.

This implementation is based on the second Ricart-Agrawala algorithm.
The implementation should satisfy the following requests:
    --  when starting, the peer with the smallest id in the peer list
        should get the token.
    -- access to the state of each peer (for example the request and
        token dictionaries, and the and peer_list) should be
        protected.
    --  the implementation should graciously handle situations when a
        peer dies unexpectedly. All exceptions coming from calling
        peers that have died, should be handled such as the rest of the
        peers in the system are still working. Whenever a peer has been
        detected as dead, the token, request, and peer_list
        dictionaries should be updated accordingly.
    --  when the peer that has the token (either TOKEN_PRESENT or
        TOKEN_HELD) quits, it should pass the token to some other peer.
    --  For simplicity, we shall not handle the case when the peer
        holding the token dies unexpectedly.

"""

NO_TOKEN = 0
TOKEN_PRESENT = 1
TOKEN_HELD = 2
"""sudo code for second Ricart-Agrawala algorithm:
# Token-based Ricart-Agrawala (Second Algorithm)

# Per-process state at process Pi:
state ∈ { NO_TOKEN, TOKEN_PRESENT, TOKEN_HELD }          # Token state of Pi 
C := 0                                                   # Lamport logical clock
request[1..n] := 0                                       # request[j] = last request timestamp seen from Pj 
token[1..n] := 0                                         # token[j] = last held token timestamp of Pj (only valid if Pi has token)

----------------------------------------------------------------
# Initialization (RI)
# One process Px starts with the token.
for each process Pi:
    state := NO_TOKEN
choose one process Px:
    statePx := TOKEN_PRESENT
for k in 1..n:
    token[k] := 0
for each process Pi, for k in 1..n:
    request[k] := 0

----------------------------------------------------------------
# Request entry to critical section (RA)
# Executed when Pi wants to enter CS
on acquire():
    if state == NO_TOKEN:
        C := C + 1
        TPi := C
        multicast REQUEST(TPi, i) to all processes
        wait until TOKEN is received
    state := TOKEN_HELD
    enter CS

----------------------------------------------------------------
# Handle incoming request (RH)
# Executed at Pi when it receives REQUEST(TPj, j)
on receive REQUEST(TPj, j):
    request[j] := max(request[j], TPj)                   # record newest request time from Pj 
    if state == TOKEN_PRESENT:                           # Pi has token but isn't using it
        # trigger the same logic as release-rule RR2
        try_pass_token_round_robin()

----------------------------------------------------------------
# Release critical section / pass token (RR)
# Executed when Pi leaves CS, OR when Pi holds token unused and got a request
on release():
    state := TOKEN_PRESENT
    try_pass_token_round_robin()

procedure try_pass_token_round_robin():
    # Search for a pending requester in round-robin order:
    # i+1, i+2, ..., n, 1, 2, ..., i-1
    for k in [i+1, i+2, ..., n, 1, 2, ..., i-1]:
        if request[k] > token[k]:                        # pending iff request[k] > token[k] 
            C := C + 1
            token[i] := C                                # store Pi's last token-holding time in token 
            state := NO_TOKEN
            send TOKEN(token[1..n]) to Pk
            break
    # If no pending request found: keep token (stay TOKEN_PRESENT)
# Round-robin is used to avoid starvation (fairness). 

----------------------------------------------------------------
# Handle incoming token
on receive TOKEN(tok):
    token := tok
    state := TOKEN_PRESENT
    # if acquire() is waiting, wake it up so it can do:
    # state := TOKEN_HELD ; enter CS
"""


class DistributedLock(object):
    """Implementation of distributed mutual exclusion for a list of peers.

    Public methods:
        --  __init__(owner, peer_list)
        --  initialize()
        --  destroy()
        --  register_peer(pid)
        --  unregister_peer(pid)
        --  acquire()
        --  release()
        --  request_token(time, pid)
        --  obtain_token(token)
        --  display_status()

    """

    def __init__(self, owner, peer_list):
        self.peer_list = peer_list
        self.owner = owner
        self.time = 0
        self.token = None
        self.request = {}
        self.state = NO_TOKEN

    def _prepare(self, token):
        """Prepare the token to be sent as a JSON message.

        This step is necessary because in the JSON standard, the key to
        a dictionary must be a string whild in the token the key is
        integer.
        """
        return list(token.items())

    def _unprepare(self, token):
        """The reverse operation to the one above."""
        return dict(token)

    # Public methods

    def initialize(self):
        """ Initialize the state, request, and token dicts of the lock.

        Since the state of the distributed lock is linked with the
        number of peers among which the lock is distributed, we can
        utilize the lock of peer_list to protect the state of the
        distributed lock (strongly suggested).

        NOTE: peer_list must already be populated when this
        function is called.

        """
        # Protect distributed-lock state with the same lock that protects peer_list.
        self.peer_list.lock.acquire()
        try:
            # NOTE: peer_list.get_peers() returns a dict {pid: Stub(...)} for OTHER peers.
            peers_dict = self.peer_list.get_peers()
            all_pids = list(peers_dict.keys())

            # Include myself as well (not stored in peer_list.peers).
            my_pid = self.owner.id
            if my_pid not in all_pids:
                all_pids.append(my_pid)

            all_pids = sorted(all_pids)

            # Logical time starts at 0 for everyone.
            self.time = 0

            # request[pid] = last request timestamp seen from pid
            self.request = {pid: 0 for pid in all_pids}

            # Token is held by the peer with the smallest id at startup.
            smallest_pid = all_pids[0]
            if my_pid == smallest_pid:
                # token[pid] = last time pid held the token
                self.token = {pid: 0 for pid in all_pids}
                self.state = TOKEN_PRESENT
            else:
                self.token = None
                self.state = NO_TOKEN

        finally:
            self.peer_list.lock.release()

    def destroy(self):
        """ The object is being destroyed.

        If we have the token (TOKEN_PRESENT or TOKEN_HELD), we must
        give it to someone else.

        """
        #
        # Your code here.
        #
        pass

    def register_peer(self, pid):
        """Called when a new peer joins the system."""
        #
        # Your code here.
        #
        pass

    def unregister_peer(self, pid):
        """Called when a peer leaves the system."""
        #
        # Your code here.
        #
        pass

    def acquire(self):
        """Called when this object tries to acquire the lock."""
        print("Trying to acquire the lock...")
        #
        # Your code here.
        #
        pass

    def release(self):
        """Called when this object releases the lock."""
        print("Releasing the lock...")
        #
        # Your code here.
        #
        pass

    def request_token(self, time, pid):
        """Called when some other object requests the token from us."""
        #
        # Your code here.
        #
        pass

    def obtain_token(self, token):
        """Called when some other object is giving us the token."""
        print("Receiving the token...")
        #
        # Your code here.
        #
        pass

    def display_status(self):
        """Print the status of this peer."""
        self.peer_list.lock.acquire()
        try:
            nt = self.state == NO_TOKEN
            tp = self.state == TOKEN_PRESENT
            th = self.state == TOKEN_HELD
            print("State   :: no token      : {0}".format(nt))
            print("           token present : {0}".format(tp))
            print("           token held    : {0}".format(th))
            print("Request :: {0}".format(self.request))
            print("Token   :: {0}".format(self.token))
            print("Time    :: {0}".format(self.time))
        finally:
            self.peer_list.lock.release()
