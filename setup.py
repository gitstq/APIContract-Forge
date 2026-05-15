#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔧 APIContract-Forge - Setup Script
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding='utf-8') if readme_path.exists() else ""

setup(
    name="apicontract-forge",
    version="1.0.0",
    author="APIContract-Forge Team",
    author_email="",
    description="🔧 Lightweight API Contract Testing & Documentation Sync Engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gitstq/APIContract-Forge",
    py_modules=["apicontract_forge"],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "Topic :: Software Development :: Documentation",
        "Topic :: Internet :: WWW/HTTP",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
    entry_points={
        "console_scripts": [
            "apicontract-forge=apicontract_forge:main",
            "apiforge=apicontract_forge:main",
        ],
    },
    keywords=[
        "api",
        "openapi",
        "swagger",
        "contract-testing",
        "documentation",
        "cli",
        "testing",
        "validation",
    ],
    project_urls={
        "Bug Reports": "https://github.com/gitstq/APIContract-Forge/issues",
        "Source": "https://github.com/gitstq/APIContract-Forge",
    },
)
