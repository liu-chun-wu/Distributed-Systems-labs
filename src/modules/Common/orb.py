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
"""References
# W3Schools - Python JSON: https://www.w3schools.com/python/python_json.asp
# W3Schools - JSON module reference: https://www.w3schools.com/python/ref_module_json.asp

# W3Schools - Python socket module reference: https://www.w3schools.com/python/ref_module_socket.asp
# W3Schools - Python threading module reference: https://www.w3schools.com/python/ref_module_threading.asp

# W3Schools - try/except (exception handling): https://www.w3schools.com/python/python_try_except.asp
# W3Schools - raise keyword: https://www.w3schools.com/python/ref_keyword_raise.asp
# W3Schools - Built-in exceptions reference: https://www.w3schools.com/python/python_ref_exceptions.asp

# W3Schools - getattr(): https://www.w3schools.com/python/ref_func_getattr.asp
# W3Schools - globals(): https://www.w3schools.com/python/ref_func_globals.asp
# W3Schools - type(): https://www.w3schools.com/python/ref_func_type.asp
# W3Schools - isinstance(): https://www.w3schools.com/python/ref_func_isinstance.asp
"""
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
        self._remote_exceptions = {}

    def _resolve_exception_class(self, exc_name):
        global_exc_cls = globals().get(exc_name)
        if isinstance(global_exc_cls, type):
            return global_exc_cls

        remote_exc_cls = self._remote_exceptions.get(exc_name)
        if isinstance(remote_exc_cls, type):
            return remote_exc_cls

        exc_cls = type(exc_name, (BaseException, ), {})
        self._remote_exceptions[exc_name] = exc_cls
        return exc_cls

    def _rmi(self, method, *args):
        """
        Perform a Remote Method Invocation (RMI) on the remote object.

        Protocol:
        - One JSON object per line (newline-terminated).
        - Reply is either:
            {"result": ...}
            or
            {"error": {"name": "...", "args": [...]}}
        """
        request_obj = {
            "method": method,
            "args": list(args),
        }

        try:
            with socket.create_connection(self.address, timeout=3.0) as sock:
                # Wrap the socket into a text file-like object for line-based JSON.
                # IMPORTANT: We must flush() after write(), otherwise the data may stay buffered.
                f = sock.makefile(mode="rw", encoding="utf-8", newline="\n")

                # Send request (one JSON line)
                f.write(json.dumps(request_obj) + "\n")
                f.flush()

                # Receive reply (one JSON line)
                line = f.readline()
                if line == "":
                    raise CommunicationError(
                        "Connection closed while waiting for reply")

        except (OSError, CommunicationError) as e:
            if isinstance(e, CommunicationError):
                raise
            raise CommunicationError(str(e))

        # Decode reply JSON
        try:
            reply = json.loads(line)
        except json.JSONDecodeError as e:
            raise CommunicationError(f"Invalid JSON reply: {e}")

        # Handle error vs result
        if isinstance(
                reply,
                dict) and "error" in reply and reply["error"] is not None:
            err = reply["error"]
            if not isinstance(err, dict) or "name" not in err:
                raise CommunicationError(f"Malformed error reply: {reply}")

            exc_name = err.get("name")
            exc_args = err.get("args", [])
            if not isinstance(exc_args, list):
                exc_args = [exc_args]

            # Dynamically create exception class if it does not exist locally.
            exc_cls = self._resolve_exception_class(exc_name)

            raise exc_cls(*exc_args)

        if isinstance(reply, dict) and "result" in reply:
            return reply["result"]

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
        """
        Handle exactly one incoming RMI request on this TCP connection.

        Line-based JSON protocol (Lab1/Lab2 style):
        - Request: {"method": <str>, "args": <list>}\n
        - Reply success: {"result": <value>}\n
        - Reply error: {"error": {"name": <ExceptionClassName>, "args": [..]}}\n
        """
        try:
            # Wrap the connection as a text stream for newline-delimited JSON.
            # IMPORTANT: Always flush() after writing, because makefile() is buffered.
            f = self.conn.makefile(mode="rw", encoding="utf-8", newline="\n")

            # --- 1) Read one JSON line ---
            line = f.readline()
            if line == "":
                # Client closed connection without sending anything.
                return

            # --- 2) Parse JSON request ---
            try:
                req = json.loads(line)
            except json.JSONDecodeError as e:
                reply = {
                    "error": {
                        "name": "CommunicationError",
                        "args": [f"Invalid JSON request: {e}"]
                    }
                }
                f.write(json.dumps(reply) + "\n")
                f.flush()
                return

            # Defensive checks
            if (not isinstance(req, dict)) or ("method"
                                               not in req) or ("args"
                                                               not in req):
                reply = {
                    "error": {
                        "name": "CommunicationError",
                        "args": [f"Malformed request: {req}"]
                    }
                }
                f.write(json.dumps(reply) + "\n")
                f.flush()
                return

            method_name = req["method"]
            args = req["args"]
            if not isinstance(method_name, str) or not isinstance(args, list):
                reply = {
                    "error": {
                        "name": "CommunicationError",
                        "args": [f"Malformed request fields: {req}"]
                    }
                }
                f.write(json.dumps(reply) + "\n")
                f.flush()
                return

            # DEBUG: show Name Service check() payloads (optional but useful)
            # if method_name == "check":
            #     print(f"[NS-CHECK] from={self.addr} payload={req}", flush=True)

            # --- 3) Dispatch to owner object ---
            try:
                target = getattr(self.owner, method_name)
            except AttributeError:
                reply = {
                    "error": {
                        "name": "AttributeError",
                        "args": [f"No such method: {method_name}"]
                    }
                }
                f.write(json.dumps(reply) + "\n")
                f.flush()
                return

            try:
                result = target(*args)
                reply = {"result": result}
            except BaseException as e:
                reply = {
                    "error": {
                        "name": e.__class__.__name__,
                        "args": list(getattr(e, "args", []))
                    }
                }

            # --- 4) Send reply ---
            f.write(json.dumps(reply) + "\n")
            f.flush()

        finally:
            # Always close the underlying connection.
            try:
                self.conn.close()
            except OSError:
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

        # --- Create a TCP listening socket for incoming RMI calls ---
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        # We set SO_REUSEADDR to avoid "Address already in use" during rapid restarts.
        # for development convenience. In production, you might want to handle this more carefully.
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Bind and listen. Note: owner passes ('', port) so it listens on all interfaces.
        self.sock.bind(self.address)
        self.sock.listen(50)  # backlog: allow bursts of incoming connections

    def run(self):
        """
        Accept incoming TCP connections and hand each one off to a Request thread.
        """
        while True:
            try:
                conn, addr = self.sock.accept()
            except OSError:
                # Socket closed or fatal error -> exit accept loop.
                return

            # Handle the connection in a separate thread so the skeleton can keep accepting.
            Request(self.owner, conn, addr).start()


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
