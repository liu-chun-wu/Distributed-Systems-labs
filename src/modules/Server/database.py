# -----------------------------------------------------------------------------
# Distributed Systems (TDDD25)
# -----------------------------------------------------------------------------
# Author: Sergiu Rafiliu (sergiu.rafiliu@liu.se)
# Modified: 24 July 2013
#
# Copyright 2012 Linkoping University
# -----------------------------------------------------------------------------

"""Implementation of a simple database class."""

import random

class Database(object):

    """Class containing a database implementation."""

    def __init__(self, db_file):

        self.db_file = db_file
        self.rand = random.Random()
        self.rand.seed()

        content = open(self.db_file).read()
        if not content:
            self.fortunes = []
        else:
            self.fortunes = content.split("\n%\n")

    def read(self):
        """Read a random location in the database."""
      
        try:
            return self.rand.choice(self.fortunes)
        except Exception as e:
            raise e
        

    def write(self, fortune):
        """Write a new fortune to the database."""

        self.fortunes.append(fortune)
        open(self.db_file, "a").write(fortune+ "\n%\n")
        

        

