#!/usr/bin/env python3

# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 31 July 2013
#
# Copyright 2012 Linkoping University
# -----------------------------------------------------------------------------
"""Server that serves clients trying to work with the database."""

import threading
import socket
import json
import random
import argparse
import sys

sys.path.append("../modules")
from Server.database import Database
from Server.Lock.readWriteLock import ReadWriteLock

# Max number of bytes allowed for a single JSON request line (newline-delimited protocol).
MAX_REQUEST_LINE_BYTES = 8192  # 8 KB is plenty for this lab's requests
# Max time to wait for a client to send a full request line / allow the server to reply.
CONN_READ_TIMEOUT = 15.0  # seconds

# -----------------------------------------------------------------------------
# Initialize and read the command line arguments
# -----------------------------------------------------------------------------

rand = random.Random()
rand.seed()
description = """\
Server for a fortune database. It allows clients to access the database in
parallel.\
"""
parser = argparse.ArgumentParser(description=description)
parser.add_argument(
    "-p",
    "--port",
    metavar="PORT",
    dest="port",
    type=int,
    default=rand.randint(1, 10000) + 40000,
    choices=range(40001, 50000),
    help="Set the port to listen to. Values in [40001, 50000]. "
    "The default value is chosen at random.")
parser.add_argument("-f",
                    "--file",
                    metavar="FILE",
                    dest="file",
                    default="dbs/fortune.db",
                    help="Set the database file. Default: dbs/fortune.db.")
opts = parser.parse_args()

db_file = opts.file
server_address = ("", opts.port)

# -----------------------------------------------------------------------------
# Auxiliary classes
# -----------------------------------------------------------------------------
"""
References:
https://www.w3schools.com/python/python_try_except.asp
https://www.w3schools.com/python/python_json.asp
"""


class Server(object):
    """Class that provides synchronous access to the database."""

    def __init__(self, db_file):
        self.db = Database(db_file)
        self.rw_lock = ReadWriteLock()

    # Public methods

    def read(self):
        #
        # Your code here.
        # Don't forget about locking!
        #
        self.rw_lock.read_acquire()
        # try-finally block ensures that the lock is released even if an error occurs
        try:
            return self.db.read()
        finally:
            self.rw_lock.read_release()

    def write(self, fortune):
        #
        # Your code here.
        # Don't forget about locking!
        #
        self.rw_lock.write_acquire()
        # try-finally block ensures that the lock is released even if an error occurs
        try:
            return self.db.write(fortune)
        finally:
            self.rw_lock.write_release()


class Request(threading.Thread):
    """ Class for handling incoming requests.
        Each request is handled in a separate thread.
    """

    def __init__(self, db_server, conn, addr):
        threading.Thread.__init__(self)
        self.db_server = db_server
        self.conn = conn
        self.addr = addr
        self.daemon = True

    # Private methods

    def process_request(self, request):
        """ Process a JSON formated request, send it to the database, and
            return the result.

            The request format is:
                {
                    "method": method_name,
                    "args": method_arguments
                }

            The returned result is a JSON of the following format:
                -- in case of no error:
                    {
                        "result": method_result
                    }
                -- in case of error:
                    {
                        "error": {
                            "name": error_class_name,
                            "args": error_arguments
                        }
                    }
        """
        #
        # Your code here.
        #
        import json

        def error_response(exc):
            # Serialize exception class name + args (must be JSON-serializable)
            return json.dumps({
                "error": {
                    "name": exc.__class__.__name__,
                    "args": list(getattr(exc, "args", ()))
                }
            })

        try:
            # 1) Parse JSON
            data = json.loads(request)

            # 2) Validate basic structure
            if not isinstance(data, dict):
                raise ValueError("Request must be a JSON object")

            if "method" not in data:
                raise ValueError("Missing 'method'")
            if "args" not in data:
                raise ValueError("Missing 'args'")

            method = data["method"]
            args = data["args"]

            if not isinstance(method, str):
                raise ValueError("'method' must be a string")
            if not isinstance(args, list):
                raise ValueError("'args' must be a list")

            # 3) Allow only known RPC methods (basic safety)
            if method not in ("read", "write"):
                raise AttributeError(f"Unknown method: {method}")

            # 4) Dispatch: call Server.<method>(*args)
            func = getattr(self.db_server, method)
            result = func(*args)

            # 5) Success response
            return json.dumps({"result": result})

        except Exception as e:
            # Any failure becomes a protocol error response
            return error_response(e)

    def run(self):
        try:
            # Threat the socket as a file stream.
            worker = self.conn.makefile(mode="rw")
            # Read the request in a serialized form (JSON).
            # Note how a line is supposed to end.
            # https://docs.python.org/3.10/library/io.html#io.IOBase.readline
            # request = worker.readline()

            # Apply a read timeout so a client cannot keep a thread blocked forever.
            # This also bounds how long readline() may block while waiting for '\n'.
            self.conn.settimeout(CONN_READ_TIMEOUT)

            # Read at most MAX_REQUEST_LINE_BYTES + 1 bytes so we can detect oversize lines.
            request = worker.readline(MAX_REQUEST_LINE_BYTES + 1)

            # If we hit the limit without seeing a newline, the request line is too long.
            # This prevents a malicious client from sending an unbounded line (DoS).
            if len(request
                   ) > MAX_REQUEST_LINE_BYTES and not request.endswith("\n"):
                # Reply with a normal error JSON (same shape as other server-side errors),
                # then close the connection by returning from run().
                result = json.dumps({
                    "error": {
                        "name": "ValueError",
                        "args": ["Request line too long"]
                    }
                })
                worker.write(result + "\n")
                worker.flush()
                return

            # Process the request.
            result = self.process_request(request)
            # Send the result.
            worker.write(result + '\n')
            worker.flush()
        except Exception as e:
            # Catch all errors in order to prevent the object from crashing
            # due to bad connections coming from outside.
            print("The connection to the caller has died:")
            print("\t{}: {}".format(type(e), e))
        finally:
            self.conn.close()


# -----------------------------------------------------------------------------
# The main program
# -----------------------------------------------------------------------------

print("Listening to: {}:{}".format(socket.getfqdn(), opts.port))
with open("srv_address.tmp", "w") as f:
    f.write("{}:{}\n".format(socket.getfqdn(), opts.port))

sync_db = Server(db_file)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind(server_address)
server.listen(1)

print("Press Ctrl-C to stop the server...")

try:
    while True:
        try:
            conn, addr = server.accept()
            req = Request(sync_db, conn, addr)
            print("Serving a request from {0}".format(addr))
            req.start()
        except socket.error:
            continue
except KeyboardInterrupt:
    pass
