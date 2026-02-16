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

# -----------------------------------------------------------------------------
# Helper functions: newline-delimited JSON (Lab 1 style)
# -----------------------------------------------------------------------------


def _send_json_line(conn, obj):
    """Send exactly one JSON object terminated by a newline."""
    data = (json.dumps(obj) + "\n").encode("utf-8")
    conn.sendall(data)


def _recv_json_line(conn):
    """
    Receive exactly one newline-delimited JSON object.
    Reads until '\\n' to avoid partial reads.
    """
    buf = bytearray()
    while True:
        chunk = conn.recv(4096)
        if not chunk:
            raise CommunicationError(
                "Connection closed while waiting for JSON line")
        buf.extend(chunk)
        if b"\n" in chunk:
            break

    line, _, _rest = buf.partition(b"\n")
    try:
        return json.loads(line.decode("utf-8"))
    except Exception as e:
        raise CommunicationError(f"Invalid JSON received: {e}")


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
        #
        # Your code here.
        #
        """
        Remote Method Invocation (RMI) using newline-delimited JSON.

        Request:
        {"method": "<name>", "args": [ ... ]}

        Reply (success):
        {"result": <any JSON value>}

        Reply (error):
        {"error": {"name": "<ExcClassName>", "args": [ ... ]}}
        """
        request = {"method": method, "args": list(args)}

        try:
            # NOTE: Using create_connection keeps it simple for the lab.
            with socket.create_connection(self.address, timeout=5) as conn:
                _send_json_line(conn, request)
                reply = _recv_json_line(conn)
        except OSError as e:
            raise CommunicationError(str(e))

        if not isinstance(reply, dict):
            raise CommunicationError("Reply is not a JSON object")

        if "error" in reply:
            err = reply["error"]
            name = "RemoteError"
            eargs = []
            if isinstance(err, dict):
                name = err.get("name", name)
                eargs = err.get("args", [])
            if not isinstance(eargs, list):
                eargs = [eargs]

            # Re-raise remote exception locally (lab requirement)
            RemoteExc = type(str(name), (BaseException, ), {})
            raise RemoteExc(*eargs)

        if "result" not in reply:
            raise CommunicationError("Malformed reply: missing 'result'")

        return reply["result"]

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
        """
        Handle exactly one incoming connection:
        - read one JSON request line
        - dispatch to owner.<method>(*args)
        - send JSON reply with result or serialized exception
        """
        try:
            req = _recv_json_line(self.conn)

            if not isinstance(
                    req, dict) or "method" not in req or "args" not in req:
                raise CommunicationError("Malformed request")

            method = req["method"]
            args = req["args"]

            if not isinstance(method, str) or not isinstance(args, list):
                raise CommunicationError("Malformed request fields")

            if not hasattr(self.owner, method):
                raise AttributeError(f"No such method: {method}")

            fn = getattr(self.owner, method)
            result = fn(*args)

            reply = {"result": result}

        except BaseException as e:
            reply = {
                "error": {
                    "name": e.__class__.__name__,
                    "args": list(getattr(e, "args", [])),
                }
            }

        try:
            _send_json_line(self.conn, reply)
        finally:
            try:
                self.conn.close()
            except Exception:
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

        # Create and start a listening socket for incoming RMI calls.
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(self.address)
        self.sock.listen(50)

    def run(self):
        #
        # Your code here.
        #

        # Accept connections forever; each connection is handled by a Request thread.
        while True:
            try:
                conn, addr = self.sock.accept()
                Request(self.owner, conn, addr).start()
            except Exception:
                continue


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
        self.id, self.hash = self.name_service.register(
            self.type, self.address)

    def destroy(self):
        """Unregister the object before removal."""

        self.name_service.unregister(self.id, self.type, self.hash)

    def check(self):
        """Checking to see if the object is still alive."""

        return (self.id, self.type)
