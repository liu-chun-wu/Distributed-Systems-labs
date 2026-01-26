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
        self.fortunes = content.split("\n%\n")
        #
        # Your code here.
        #
        pass

    def read(self):
        """Read a random location in the database."""
      
        if self.fortunes:
            random_fortune = self.rand.choice(self.fortunes)
            return random_fortune
        #
        # Your code here.
        #
        pass

    def write(self, fortune):
        """Write a new fortune to the database."""
        #
        # Your code here.
        #
        self.fortunes.append(fortune)
        open(self.db_file, "a").write(fortune+ "\n%\n")
        

        pass

