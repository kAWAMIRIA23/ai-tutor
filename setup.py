from setuptools import setup, find_packages

setup(
    name="learning_agent_local",
    version="0.0.1",
    packages=find_packages(where="learning-agent"),
    package_dir={"": "learning-agent"},
)
