# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 16 March 2017
#
# Copyright 2012-2017 Linkoping University
# -----------------------------------------------------------------------------

import threading
import socket
import json

"""Object Request Broker

This module implements the infrastructure needed to transparently create
objects that communicate via networks. This infrastructure consists of:

--  Strub ::
        Represents the image of a remote object on the local machine.
        Used to connect to remote objects. Also called Proxy.
--  Skeleton ::
        Used to listen to incoming connections and forward them to the
        main object.
--  Peer ::
        Class that implements basic bidirectional (Stub/Skeleton)
        communication. Any object wishing to transparently interact with
        remote objects should extend this class.

"""


class CommunicationError(Exception):
    pass


class Stub(object):

    """ Stub for generic objects distributed over the network.

    This is  wrapper object for a socket.

    """

    def __init__(self, address):
        self.address = tuple(address)

    def _rmi(self, method, *args):
        """
        Perform a Remote Method Invocation (RMI) on the remote object.

        Expected request/response style (Lab1/Lab2):
        - Send one JSON object describing the call.
        - Receive one JSON object containing either:
            * {"result": <value>}  (success)
            * {"error": {"name": <ExceptionClassName>, "args": [..]}} (failure)

        Any network/protocol issue should raise CommunicationError.
        """

        # --- 1) Build request message (marshall) ---
        request_obj = {
            "method": method,
            "args": list(args),
        }

        wire = (json.dumps(request_obj) + "\n").encode("utf-8")

        # --- 2) Send request and receive reply (request/reply over TCP) ---
        try:
            # Use a short timeout so failures don't block forever.
            with socket.create_connection(self.address, timeout=3.0) as sock:
                sock.sendall(wire)

                # Read until newline (one JSON object per line).
                buf = b""
                while b"\n" not in buf:
                    chunk = sock.recv(4096)
                    if not chunk:
                        # Connection closed before we got a full JSON reply.
                        raise CommunicationError("Connection closed while waiting for reply")
                    buf += chunk

        except (OSError, CommunicationError) as e:
            # Wrap any socket-level failure as a CommunicationError (lab requirement).
            if isinstance(e, CommunicationError):
                raise
            raise CommunicationError(str(e))

        # --- 3) Decode reply (unmarshall) ---
        line = buf.split(b"\n", 1)[0].decode("utf-8", errors="strict")
        try:
            reply = json.loads(line)
        except json.JSONDecodeError as e:
            raise CommunicationError(f"Invalid JSON reply: {e}")

        # --- 4) Handle success vs error ---
        if isinstance(reply, dict) and "error" in reply and reply["error"] is not None:
            err = reply["error"]

            # Defensive parsing (protocol violations -> CommunicationError)
            if not isinstance(err, dict) or "name" not in err:
                raise CommunicationError(f"Malformed error reply: {reply}")

            exc_name = err.get("name")
            exc_args = err.get("args", [])

            # The lab requires: raise the exception as if it occurred locally,
            # and do NOT assume the exception class exists locally.
            if not isinstance(exc_args, list):
                exc_args = [exc_args]

            # Create a new exception class dynamically if it's not available.
            exc_cls = globals().get(exc_name)
            if exc_cls is None or not isinstance(exc_cls, type):
                exc_cls = type(exc_name, (BaseException,), {})
                globals()[exc_name] = exc_cls

            raise exc_cls(*exc_args)

        if isinstance(reply, dict) and "result" in reply:
            return reply["result"]

        # If neither result nor error exists, protocol is broken.
        raise CommunicationError(f"Malformed reply: {reply}")


    def __getattr__(self, attr):
        """Forward call to name over the network at the given address."""
        def rmi_call(*args):
            return self._rmi(attr, *args)
        return rmi_call


class Request(threading.Thread):

    """Run the incoming requests on the owner object of the skeleton."""

    def __init__(self, owner, conn, addr):
        threading.Thread.__init__(self)
        self.addr = addr
        self.conn = conn
        self.owner = owner
        self.daemon = True

    def run(self):
        #
        # Your code here.
        #
        pass


class Skeleton(threading.Thread):

    """ Skeleton class for a generic owner.

    This is used to listen to an address of the network, manage incoming
    connections and forward calls to the generic owner class.

    """

    def __init__(self, owner, address):
        threading.Thread.__init__(self)
        self.address = address
        self.owner = owner
        self.daemon = True
        #
        # Your code here.
        #
        pass

    def run(self):
        #
        # Your code here.
        #
        pass


class Peer:

    """Class, extended by objects that communicate over the network."""

    def __init__(self, l_address, ns_address, ptype):
        self.type = ptype
        self.hash = ""
        self.id = -1
        self.address = l_address
        self.skeleton = Skeleton(self, ('', l_address[1]))
        self.name_service_address = ns_address
        self.name_service = Stub(self.name_service_address)

    # Public methods

    def start(self):
        """Start the communication interface."""

        self.skeleton.start()
        self.id, self.hash = self.name_service.register(self.type,
                                                        self.address)

    def destroy(self):
        """Unregister the object before removal."""

        self.name_service.unregister(self.id, self.type, self.hash)

    def check(self):
        """Checking to see if the object is still alive."""

        return (self.id, self.type)
