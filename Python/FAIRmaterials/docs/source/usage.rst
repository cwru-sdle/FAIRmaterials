Usage
=====

Installation
------------

.. code-block:: bash

   pip install FAIRmaterials

Quick example
-------------

On the command line:

.. code-block:: bash

   # Extracting the value from nodes
   fairmaterials get ML-Ex-FAIRmat.jsonld SMILES

   # Adding another instance of the SMILES class and check
   fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO" UNITLESS out.jsonld
   fairmaterials get out.jsonld SMILES
   fairmaterials validate out.jsonld

   # See what changed, and draw it
   fairmaterials diff ML-Ex-FAIRmat.jsonld out.jsonld
   fairmaterials plot out.jsonld view.html --compare=ML-Ex-FAIRmat.jsonld

The same from Python:

.. code-block:: python

   import json
   from FAIRmaterials import add_instance, get_value, validate_jsonld

   # Extracting the value from nodes
   print(get_value("ML-Ex-FAIRmat.jsonld", "SMILES"))

   # Adding another instance of the SMILES class and check
   new = add_instance("ML-Ex-FAIRmat.jsonld", "SMILES", "CCO")
   print(get_value(new, "SMILES"))
   json.dump(new, open("out.jsonld", "w"), indent=2)
   print(validate_jsonld("out.jsonld"))

Guides and reference
--------------------

.. toctree::
   :maxdepth: 1

   overview
   installation
   quickstart
   data-format
   plotting
   converter
   command-line
   python-functions
   validation
   structure
   limitations
   development
