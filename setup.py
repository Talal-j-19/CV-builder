from setuptools import setup, find_packages

setup(
    name="cv-generator",
    version="0.1.0",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "google-generativeai>=0.3.0",
        "python-dotenv>=1.0.0",
        "Pillow>=10.0.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "fastapi>=0.110.0",
        "uvicorn[standard]>=0.23.0",
    ],
    entry_points={
        "console_scripts": [
            "cv-gen=cv_generator.cli:cli",
        ],
    },
)
