#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🧪 APIContract-Forge - Unit Tests for OpenAPI Validator
"""

import sys
import os
import json
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apicontract_forge import OpenAPIValidator, ContractTestGenerator, DocSyncEngine, ChangeImpactAnalyzer


class TestOpenAPIValidator(unittest.TestCase):
    """Test cases for OpenAPIValidator"""
    
    def setUp(self):
        self.validator = OpenAPIValidator()
    
    def test_valid_openapi_v3(self):
        """Test validation of valid OpenAPI 3.0 spec"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Test API",
                "version": "1.0.0"
            },
            "paths": {
                "/users": {
                    "get": {
                        "operationId": "listUsers",
                        "responses": {
                            "200": {
                                "description": "Success"
                            }
                        }
                    }
                }
            }
        }
        
        is_valid, errors, warnings = self.validator.validate(spec)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_missing_required_fields(self):
        """Test validation catches missing required fields"""
        spec = {
            "openapi": "3.0.0",
            "paths": {}
        }
        
        is_valid, errors, warnings = self.validator.validate(spec)
        self.assertFalse(is_valid)
        self.assertTrue(any("info" in e for e in errors))
    
    def test_invalid_path_format(self):
        """Test validation catches invalid path format"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Test API",
                "version": "1.0.0"
            },
            "paths": {
                "users": {  # Missing leading slash
                    "get": {
                        "responses": {
                            "200": {"description": "Success"}
                        }
                    }
                }
            }
        }
        
        is_valid, errors, warnings = self.validator.validate(spec)
        self.assertFalse(is_valid)
        self.assertTrue(any("start with" in e for e in errors))
    
    def test_swagger_v2_detection(self):
        """Test Swagger 2.0 detection"""
        spec = {
            "swagger": "2.0",
            "info": {
                "title": "Test API",
                "version": "1.0.0"
            },
            "paths": {}
        }
        
        version = self.validator._detect_version(spec)
        self.assertEqual(version, "2.0")
    
    def test_yaml_parsing(self):
        """Test basic YAML parsing"""
        yaml_content = """
openapi: 3.0.0
info:
  title: Test API
  version: 1.0.0
paths: {}
"""
        
        spec = self.validator._parse_yaml(yaml_content)
        self.assertIsNotNone(spec)
        self.assertEqual(spec.get('openapi'), '3.0.0')


class TestContractTestGenerator(unittest.TestCase):
    """Test cases for ContractTestGenerator"""
    
    def setUp(self):
        self.spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0.0"},
            "paths": {
                "/users": {
                    "get": {
                        "operationId": "listUsers",
                        "summary": "List users",
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        self.generator = ContractTestGenerator(self.spec)
    
    def test_generate_python_tests(self):
        """Test Python test generation"""
        tests = self.generator.generate_tests("python")
        self.assertIn("import unittest", tests)
        self.assertIn("class APIContractTests", tests)
        self.assertIn("def test_listUsers_0", tests)
    
    def test_generate_curl_tests(self):
        """Test curl command generation"""
        tests = self.generator.generate_tests("curl")
        self.assertIn("#!/bin/bash", tests)
        self.assertIn("curl -X GET", tests)
    
    def test_generate_javascript_tests(self):
        """Test JavaScript test generation"""
        tests = self.generator.generate_tests("javascript")
        self.assertIn("describe('API Contract Tests'", tests)
        self.assertIn("test('GET /users'", tests)


class TestDocSyncEngine(unittest.TestCase):
    """Test cases for DocSyncEngine"""
    
    def setUp(self):
        self.spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Test API",
                "version": "1.0.0",
                "description": "A test API"
            },
            "paths": {
                "/users": {
                    "get": {
                        "operationId": "listUsers",
                        "summary": "List users",
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        self.engine = DocSyncEngine(self.spec)
    
    def test_generate_markdown_docs(self):
        """Test Markdown documentation generation"""
        docs = self.engine.generate_markdown_docs()
        self.assertIn("# Test API", docs)
        self.assertIn("## Endpoints", docs)
        self.assertIn("GET /users", docs)
    
    def test_generate_html_docs(self):
        """Test HTML documentation generation"""
        docs = self.engine.generate_html_docs()
        self.assertIn("<!DOCTYPE html>", docs)
        self.assertIn("Test API", docs)
        self.assertIn("method get", docs)


class TestChangeImpactAnalyzer(unittest.TestCase):
    """Test cases for ChangeImpactAnalyzer"""
    
    def setUp(self):
        self.old_spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0.0"},
            "paths": {
                "/users": {
                    "get": {
                        "operationId": "listUsers",
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        
        self.new_spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.1.0"},
            "paths": {
                "/users": {
                    "get": {
                        "operationId": "listUsers",
                        "responses": {"200": {"description": "Success"}}
                    }
                },
                "/posts": {
                    "get": {
                        "operationId": "listPosts",
                        "responses": {"200": {"description": "Success"}}
                    }
                }
            }
        }
        
        self.analyzer = ChangeImpactAnalyzer(self.old_spec, self.new_spec)
    
    def test_detect_added_endpoints(self):
        """Test detection of added endpoints"""
        changes = self.analyzer.analyze()
        self.assertEqual(len(changes['added']), 1)
        self.assertIn('GET /posts', [c['endpoint'] for c in changes['added']])
    
    def test_no_breaking_changes(self):
        """Test that no breaking changes are detected"""
        changes = self.analyzer.analyze()
        self.assertEqual(len(changes['breaking']), 0)
    
    def test_breaking_change_detection(self):
        """Test detection of breaking changes"""
        # Modify new spec to remove an endpoint
        breaking_spec = {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.1.0"},
            "paths": {}
        }
        
        analyzer = ChangeImpactAnalyzer(self.old_spec, breaking_spec)
        changes = analyzer.analyze()
        self.assertEqual(len(changes['breaking']), 1)
        self.assertIn('GET /users', [c['endpoint'] for c in changes['breaking']])
    
    def test_generate_report(self):
        """Test report generation"""
        changes = self.analyzer.analyze()
        report = self.analyzer.generate_report(changes)
        self.assertIn("# API Change Impact Report", report)
        self.assertIn("New Endpoints", report)


class TestIntegration(unittest.TestCase):
    """Integration tests"""
    
    def test_full_workflow(self):
        """Test complete workflow from validation to documentation"""
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "Integration Test API",
                "version": "1.0.0"
            },
            "paths": {
                "/test": {
                    "get": {
                        "operationId": "testEndpoint",
                        "summary": "Test endpoint",
                        "responses": {
                            "200": {"description": "Success"}
                        }
                    }
                }
            }
        }
        
        # Validate
        validator = OpenAPIValidator()
        is_valid, errors, warnings = validator.validate(spec)
        self.assertTrue(is_valid)
        
        # Generate tests
        generator = ContractTestGenerator(spec)
        python_tests = generator.generate_tests("python")
        self.assertIn("class APIContractTests", python_tests)
        
        # Generate docs
        engine = DocSyncEngine(spec)
        markdown_docs = engine.generate_markdown_docs()
        self.assertIn("Integration Test API", markdown_docs)


if __name__ == '__main__':
    unittest.main(verbosity=2)
