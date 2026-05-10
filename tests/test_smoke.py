import vault


def test_package_imports():
    assert isinstance(vault.__version__, str) and vault.__version__
