# Testing instructions

## Unit Tests

- Run the tox.ini file located in the root directory. This will run the integration test as well but it will pass without a JSON sample.

```console
pip install tox
tox
```

The unit tests include:

- *test_random_trees.py*: compares every method against the original recursive algorithms
  (*tests/reference.py*) on thousands of seeded random JSON trees.
- *test_deep_nesting.py*: JSON nested far beyond Python's recursion limit, and circular references.
- *test_datetimes.py*: recognized and rejected datetime formats.
- *test_stats.py*: the `stats` method and its table display.

## Integration Test

- Create a JSON file called *sample.json* in a different folder.  
- Save the absolute path to *sample.json* in the environment variable 'META_JSON_FILE_PATH'.
- Run the tox.ini file as mentioned above or execute the test manually:

```console
pip install pytest
pytest tests/integration
```

- The test will create three JSON files with the types, attributes and layers results, plus *sample_stats.txt* with the stats table, in the selected folder.

