#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔧 APIContract-Forge - Lightweight API Contract Testing & Documentation Sync Engine
轻量级API契约测试与文档同步引擎

A zero-dependency Python CLI tool for API contract testing, OpenAPI validation,
and bidirectional code-documentation synchronization.

Author: APIContract-Forge Team
License: MIT
Version: 1.0.0
"""

import sys
import os
import json
import re
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from urllib.parse import urlparse, parse_qs
from http.client import HTTPResponse
from io import BytesIO

__version__ = "1.0.0"
__author__ = "APIContract-Forge Team"

# =============================================================================
# ANSI Color Codes for Terminal Output
# =============================================================================

class Colors:
    """ANSI color codes for terminal output"""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'

# =============================================================================
# OpenAPI Schema Validator
# =============================================================================

class OpenAPIValidator:
    """Validates OpenAPI/Swagger specifications"""
    
    VALID_METHODS = {'get', 'post', 'put', 'delete', 'patch', 'head', 'options', 'trace'}
    VALID_TYPES = {'string', 'number', 'integer', 'boolean', 'array', 'object'}
    VALID_FORMATS = {'date', 'date-time', 'password', 'byte', 'binary', 'email', 'uuid', 'uri'}
    
    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.schema: Dict[str, Any] = {}
    
    def validate(self, spec: Union[str, Dict]) -> Tuple[bool, List[str], List[str]]:
        """
        Validate OpenAPI specification
        
        Args:
            spec: OpenAPI spec as dict or JSON/YAML string
            
        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        self.errors = []
        self.warnings = []
        
        # Parse spec if string
        if isinstance(spec, str):
            spec = self._parse_spec(spec)
            if spec is None:
                return False, self.errors, self.warnings
        
        self.schema = spec
        
        # Detect OpenAPI version
        version = self._detect_version(spec)
        if version == "unknown":
            self.errors.append("❌ Unable to detect OpenAPI/Swagger version")
            return False, self.errors, self.warnings
        
        print(f"{Colors.CYAN}ℹ️  Detected OpenAPI version: {version}{Colors.RESET}")
        
        # Validate based on version
        if version.startswith("3."):
            self._validate_v3(spec)
        elif version.startswith("2.") or version == "swagger":
            self._validate_v2(spec)
        
        # Validate paths
        self._validate_paths(spec)
        
        # Validate components/definitions
        self._validate_components(spec)
        
        is_valid = len(self.errors) == 0
        return is_valid, self.errors, self.warnings
    
    def _parse_spec(self, spec_str: str) -> Optional[Dict]:
        """Parse JSON or YAML specification"""
        # Try JSON first
        try:
            return json.loads(spec_str)
        except json.JSONDecodeError:
            pass
        
        # Try YAML (basic parsing)
        try:
            return self._parse_yaml(spec_str)
        except Exception as e:
            self.errors.append(f"❌ Failed to parse specification: {e}")
            return None
    
    def _parse_yaml(self, yaml_str: str) -> Dict:
        """Basic YAML parser for OpenAPI specs - using a simple line-based approach"""
        # Try to use PyYAML if available
        try:
            import yaml
            return yaml.safe_load(yaml_str)
        except ImportError:
            pass
        
        # Simple YAML to JSON converter for basic cases
        lines = yaml_str.split('\n')
        json_lines = []
        indent_stack = [0]
        in_list = [False]
        
        def escape_string(s: str) -> str:
            """Escape string for JSON"""
            s = s.replace('\\', '\\\\')
            s = s.replace('"', '\\"')
            s = s.replace('\n', '\\n')
            s = s.replace('\r', '\\r')
            s = s.replace('\t', '\\t')
            return s
        
        def is_simple_value(s: str) -> bool:
            """Check if string is a simple value that doesn't need quotes"""
            s = s.strip()
            if not s:
                return True
            if s in ('true', 'false', 'null'):
                return True
            if s.startswith('[') and s.endswith(']'):
                return True
            if s.startswith('{') and s.endswith('}'):
                return True
            try:
                float(s)
                return True
            except ValueError:
                pass
            return False
        
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.lstrip()
            
            # Skip empty lines and comments
            if not stripped or stripped.startswith('#'):
                i += 1
                continue
            
            indent = len(line) - len(stripped)
            
            # Handle list items
            if stripped.startswith('- '):
                # Pop stack if indent decreased
                while indent < indent_stack[-1]:
                    indent_stack.pop()
                    in_list.pop()
                    json_lines.append('  ' * len(indent_stack) + ']')
                
                # Start list if needed
                if not in_list[-1]:
                    in_list[-1] = True
                
                value = stripped[2:].strip()
                
                # Check if this is a key: value in a list
                if ':' in value and not value.startswith('{') and not value.startswith('['):
                    # This is a dict in a list
                    if not value.startswith('"'):
                        key, val = value.split(':', 1)
                        key = key.strip()
                        val = val.strip()
                        json_lines.append('  ' * len(indent_stack) + '{')
                        indent_stack.append(indent + 2)
                        in_list.append(False)
                        if val:
                            if is_simple_value(val):
                                json_lines.append('  ' * len(indent_stack) + f'"{key}": {val}')
                            else:
                                json_lines.append('  ' * len(indent_stack) + f'"{key}": "{escape_string(val)}"')
                        else:
                            json_lines.append('  ' * len(indent_stack) + f'"{key}":')
                    else:
                        json_lines.append('  ' * len(indent_stack) + value)
                else:
                    if is_simple_value(value):
                        json_lines.append('  ' * len(indent_stack) + value)
                    else:
                        json_lines.append('  ' * len(indent_stack) + f'"{escape_string(value)}"')
            
            # Handle key-value pairs
            elif ':' in stripped:
                # Pop stack if indent decreased
                while indent < indent_stack[-1]:
                    if in_list[-1]:
                        json_lines.append('  ' * (len(indent_stack) - 1) + ']')
                    indent_stack.pop()
                    in_list.pop()
                
                key, val = stripped.split(':', 1)
                key = key.strip()
                val = val.strip()
                
                # Check next line for nested content
                next_indent = 0
                if i + 1 < len(lines):
                    next_line = lines[i + 1]
                    if next_line.strip():
                        next_indent = len(next_line) - len(next_line.lstrip())
                
                if not val:
                    # Nested content expected
                    if next_indent > indent:
                        json_lines.append('  ' * len(indent_stack) + f'"{key}":' + ' {')
                        indent_stack.append(next_indent)
                        in_list.append(False)
                    else:
                        json_lines.append('  ' * len(indent_stack) + f'"{key}": null')
                else:
                    if is_simple_value(val):
                        json_lines.append('  ' * len(indent_stack) + f'"{key}": {val}')
                    else:
                        json_lines.append('  ' * len(indent_stack) + f'"{key}": "{escape_string(val)}"')
            
            i += 1
        
        # Close any open structures
        while len(indent_stack) > 1:
            if in_list[-1]:
                json_lines.append('  ' * (len(indent_stack) - 1) + ']')
            indent_stack.pop()
            in_list.pop()
            json_lines.append('  ' * (len(indent_stack) - 1) + '}')
        
        # Wrap in braces if needed
        if json_lines and not json_lines[0].strip().startswith('{'):
            json_lines.insert(0, '{')
            json_lines.append('}')
        
        try:
            json_str = '\n'.join(json_lines)
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            # Fallback: try to parse as simple key-value pairs
            result = {}
            current = result
            stack = [(current, 0)]
            
            for line in lines:
                stripped = line.lstrip()
                if not stripped or stripped.startswith('#'):
                    continue
                
                indent = len(line) - len(stripped)
                
                # Pop stack to appropriate level
                while stack and stack[-1][1] >= indent:
                    stack.pop()
                
                current = stack[-1][0] if stack else result
                
                if stripped.startswith('- '):
                    value = stripped[2:].strip()
                    if isinstance(current, dict):
                        # This shouldn't happen in proper YAML
                        pass
                    elif isinstance(current, list):
                        current.append(value)
                elif ':' in stripped:
                    key, val = stripped.split(':', 1)
                    key = key.strip()
                    val = val.strip()
                    
                    if not val:
                        # Assume nested dict
                        new_dict = {}
                        current[key] = new_dict
                        stack.append((new_dict, indent + 2))
                    else:
                        current[key] = val
            
            return result
    
    def _parse_yaml_value(self, value: str) -> Any:
        """Parse YAML value to appropriate type"""
        value = value.strip()
        
        if value == 'true' or value == 'True':
            return True
        if value == 'false' or value == 'False':
            return False
        if value == 'null' or value == '~':
            return None
        
        # Try integer
        try:
            return int(value)
        except ValueError:
            pass
        
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
        
        # Remove quotes if present
        if (value.startswith('"') and value.endswith('"')) or \
           (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        
        return value
    
    def _detect_version(self, spec: Dict) -> str:
        """Detect OpenAPI/Swagger version"""
        if 'openapi' in spec:
            return spec['openapi']
        elif 'swagger' in spec:
            return spec['swagger']
        return "unknown"
    
    def _validate_v3(self, spec: Dict):
        """Validate OpenAPI 3.x specification"""
        required_fields = ['openapi', 'info', 'paths']
        for field in required_fields:
            if field not in spec:
                self.errors.append(f"❌ Missing required field: {field}")
        
        if 'info' in spec:
            info = spec['info']
            if 'title' not in info:
                self.errors.append("❌ Missing info.title")
            if 'version' not in info:
                self.errors.append("❌ Missing info.version")
    
    def _validate_v2(self, spec: Dict):
        """Validate Swagger 2.0 specification"""
        required_fields = ['swagger', 'info', 'paths']
        for field in required_fields:
            if field not in spec:
                self.errors.append(f"❌ Missing required field: {field}")
        
        if 'info' in spec:
            info = spec['info']
            if 'title' not in info:
                self.errors.append("❌ Missing info.title")
            if 'version' not in info:
                self.errors.append("❌ Missing info.version")
    
    def _validate_paths(self, spec: Dict):
        """Validate API paths"""
        paths = spec.get('paths', {})
        
        if not paths:
            self.warnings.append("⚠️  No paths defined in specification")
            return
        
        if not isinstance(paths, dict):
            self.errors.append(f"❌ 'paths' must be an object, got {type(paths).__name__}")
            return
        
        for path, methods in paths.items():
            if not isinstance(path, str):
                self.errors.append(f"❌ Path must be a string, got {type(path).__name__}")
                continue
            if not path.startswith('/'):
                self.errors.append(f"❌ Path must start with '/': {path}")
            
            if not isinstance(methods, dict):
                self.errors.append(f"❌ Methods for path '{path}' must be an object")
                continue
            
            for method, operation in methods.items():
                if method in self.VALID_METHODS:
                    self._validate_operation(path, method, operation)
                elif method == 'parameters':
                    self._validate_parameters(path, operation)
    
    def _validate_operation(self, path: str, method: str, operation: Dict):
        """Validate API operation"""
        if not isinstance(operation, dict):
            self.errors.append(f"❌ Operation for {method.upper()} {path} must be an object")
            return
        
        # Check for operationId
        if 'operationId' not in operation:
            self.warnings.append(f"⚠️  Missing operationId for {method.upper()} {path}")
        
        # Validate responses
        if 'responses' not in operation:
            self.errors.append(f"❌ Missing responses for {method.upper()} {path}")
        else:
            self._validate_responses(path, method, operation['responses'])
        
        # Validate parameters
        if 'parameters' in operation:
            self._validate_parameters(f"{method.upper()} {path}", operation['parameters'])
        
        # Validate requestBody (OpenAPI 3.x)
        if 'requestBody' in operation:
            self._validate_request_body(path, method, operation['requestBody'])
    
    def _validate_responses(self, path: str, method: str, responses: Dict):
        """Validate response definitions"""
        if not responses:
            self.errors.append(f"❌ Empty responses for {method.upper()} {path}")
            return
        
        for code, response in responses.items():
            # Validate status code format
            if code != 'default':
                try:
                    code_int = int(code)
                    if not (100 <= code_int <= 599):
                        self.errors.append(f"❌ Invalid status code {code} for {method.upper()} {path}")
                except ValueError:
                    self.errors.append(f"❌ Non-numeric status code {code} for {method.upper()} {path}")
            
            if isinstance(response, dict):
                if 'description' not in response:
                    self.warnings.append(f"⚠️  Missing response description for {code} in {method.upper()} {path}")
                
                # Validate content/schema
                if 'content' in response:
                    for content_type, content in response['content'].items():
                        if 'schema' in content:
                            self._validate_schema(f"{method.upper()} {path} response {code}", content['schema'])
                elif 'schema' in response:
                    self._validate_schema(f"{method.upper()} {path} response {code}", response['schema'])
    
    def _validate_parameters(self, context: str, parameters: List):
        """Validate parameter definitions"""
        if not isinstance(parameters, list):
            self.errors.append(f"❌ Parameters must be an array in {context}")
            return
        
        for i, param in enumerate(parameters):
            if not isinstance(param, dict):
                self.errors.append(f"❌ Parameter {i} must be an object in {context}")
                continue
            
            if 'name' not in param:
                self.errors.append(f"❌ Parameter {i} missing name in {context}")
            
            if 'in' not in param:
                self.errors.append(f"❌ Parameter {i} missing 'in' field in {context}")
            elif param.get('in') not in {'query', 'header', 'path', 'formData', 'body'}:
                self.errors.append(f"❌ Invalid 'in' value for parameter {i} in {context}")
            
            if 'schema' in param:
                self._validate_schema(f"{context} parameter {param.get('name', i)}", param['schema'])
    
    def _validate_request_body(self, path: str, method: str, request_body: Dict):
        """Validate request body (OpenAPI 3.x)"""
        if not isinstance(request_body, dict):
            self.errors.append(f"❌ requestBody must be an object for {method.upper()} {path}")
            return
        
        if 'content' not in request_body:
            self.errors.append(f"❌ requestBody missing 'content' for {method.upper()} {path}")
            return
        
        for content_type, content in request_body['content'].items():
            if 'schema' in content:
                self._validate_schema(f"{method.upper()} {path} requestBody", content['schema'])
    
    def _validate_schema(self, context: str, schema: Dict):
        """Validate JSON schema"""
        if not isinstance(schema, dict):
            return
        
        schema_type = schema.get('type')
        if schema_type and schema_type not in self.VALID_TYPES:
            self.errors.append(f"❌ Invalid type '{schema_type}' in {context}")
        
        # Validate format
        fmt = schema.get('format')
        if fmt and fmt not in self.VALID_FORMATS:
            self.warnings.append(f"⚠️  Non-standard format '{fmt}' in {context}")
        
        # Validate array items
        if schema_type == 'array' and 'items' in schema:
            self._validate_schema(f"{context} items", schema['items'])
        
        # Validate object properties
        if schema_type == 'object' and 'properties' in schema:
            for prop_name, prop_schema in schema['properties'].items():
                self._validate_schema(f"{context}.{prop_name}", prop_schema)
        
        # Validate allOf, oneOf, anyOf
        for key in ['allOf', 'oneOf', 'anyOf']:
            if key in schema:
                for i, subschema in enumerate(schema[key]):
                    self._validate_schema(f"{context} {key}[{i}]", subschema)
    
    def _validate_components(self, spec: Dict):
        """Validate components/schemas"""
        # OpenAPI 3.x
        components = spec.get('components', {})
        schemas = components.get('schemas', {})
        
        # Swagger 2.0
        if not schemas:
            schemas = spec.get('definitions', {})
        
        for schema_name, schema in schemas.items():
            self._validate_schema(f"components.schemas.{schema_name}", schema)


# =============================================================================
# Contract Test Generator
# =============================================================================

class ContractTestGenerator:
    """Generates contract tests from OpenAPI specifications"""
    
    def __init__(self, spec: Dict):
        self.spec = spec
        self.version = self._detect_version(spec)
    
    def _detect_version(self, spec: Dict) -> str:
        """Detect OpenAPI/Swagger version"""
        if 'openapi' in spec:
            return spec['openapi']
        elif 'swagger' in spec:
            return spec['swagger']
        return "unknown"
    
    def generate_tests(self, output_format: str = "python") -> str:
        """
        Generate contract tests
        
        Args:
            output_format: Output format (python, javascript, curl)
            
        Returns:
            Generated test code as string
        """
        if output_format == "python":
            return self._generate_python_tests()
        elif output_format == "javascript":
            return self._generate_javascript_tests()
        elif output_format == "curl":
            return self._generate_curl_tests()
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
    
    def _generate_python_tests(self) -> str:
        """Generate Python unittest tests"""
        lines = [
            "#!/usr/bin/env python3",
            "# -*- coding: utf-8 -*-",
            "\"\"\"",
            "🧪 Auto-generated API Contract Tests",
            f"Generated by APIContract-Forge v{__version__}",
            "\"\"\"",
            "",
            "import unittest",
            "import requests",
            "import json",
            "from jsonschema import validate, ValidationError",
            "",
            f"BASE_URL = 'http://localhost:8080'  # Change to your API base URL",
            "",
            "class APIContractTests(unittest.TestCase):",
            "    \"\"\"API Contract Test Suite\"\"\"",
            "",
            "    def setUp(self):",
            "        self.session = requests.Session()",
            "        self.session.headers.update({'Content-Type': 'application/json'})",
            "",
        ]
        
        paths = self.spec.get('paths', {})
        test_count = 0
        
        for path, methods in paths.items():
            for method, operation in methods.items():
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    test_code = self._generate_python_test(path, method, operation, test_count)
                    lines.extend(test_code)
                    test_count += 1
        
        lines.extend([
            "",
            "if __name__ == '__main__':",
            "    unittest.main()",
            "",
        ])
        
        return '\n'.join(lines)
    
    def _generate_python_test(self, path: str, method: str, operation: Dict, index: int) -> List[str]:
        """Generate a single Python test method"""
        operation_id = operation.get('operationId', f"{method}_{path.replace('/', '_').replace('{', '').replace('}', '')}")
        test_name = f"test_{operation_id}_{index}"
        
        lines = [
            f"    def {test_name}(self):",
            f"        \"\"\"Test {method.upper()} {path}\"\"\"",
            f"        # {operation.get('summary', 'No summary')}",
            f"        endpoint = '{path}'",
            f"        response = self.session.{method}(BASE_URL + endpoint)",
            f"        self.assertIn(response.status_code, [200, 201, 204])",
            "",
            "        # Validate response schema",
            "        try:",
            "            data = response.json()",
            "            # TODO: Add JSON schema validation here",
            "            self.assertIsNotNone(data)",
            "        except ValueError:",
            "            pass  # Non-JSON response",
            "",
        ]
        
        return lines
    
    def _generate_javascript_tests(self) -> str:
        """Generate JavaScript/Jest tests"""
        lines = [
            "/**",
            " * 🧪 Auto-generated API Contract Tests",
            f" * Generated by APIContract-Forge v{__version__}",
            " */",
            "",
            "const axios = require('axios');",
            "",
            "const BASE_URL = 'http://localhost:8080'; // Change to your API base URL",
            "",
            "const client = axios.create({",
            "  baseURL: BASE_URL,",
            "  headers: { 'Content-Type': 'application/json' }",
            "});",
            "",
            "describe('API Contract Tests', () => {",
        ]
        
        paths = self.spec.get('paths', {})
        
        for path, methods in paths.items():
            for method, operation in methods.items():
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    test_code = self._generate_javascript_test(path, method, operation)
                    lines.extend(test_code)
        
        lines.extend([
            "});",
            "",
        ])
        
        return '\n'.join(lines)
    
    def _generate_javascript_test(self, path: str, method: str, operation: Dict) -> List[str]:
        """Generate a single JavaScript test"""
        operation_id = operation.get('operationId', f"{method}_{path.replace('/', '_')}")
        
        lines = [
            f"  test('{method.upper()} {path}', async () => {{",
            f"    // {operation.get('summary', 'No summary')}",
            f"    const response = await client.{method}('{path}');",
            f"    expect([200, 201, 204]).toContain(response.status);",
            "    expect(response.data).toBeDefined();",
            "  });",
            "",
        ]
        
        return lines
    
    def _generate_curl_tests(self) -> str:
        """Generate curl commands"""
        lines = [
            "#!/bin/bash",
            "# 🧪 Auto-generated API Contract Test Commands",
            f"# Generated by APIContract-Forge v{__version__}",
            "",
            "BASE_URL=\"http://localhost:8080\"",
            "",
        ]
        
        paths = self.spec.get('paths', {})
        
        for path, methods in paths.items():
            for method, operation in methods.items():
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    lines.extend([
                        f"# {operation.get('summary', 'No summary')}",
                        f"echo \"Testing {method.upper()} {path}\"",
                        f"curl -X {method.upper()} -H \"Content-Type: application/json\" \\",
                        f"  ${{BASE_URL}}{path}",
                        f"echo \"\"",
                        f"echo \"---\"",
                        "",
                    ])
        
        return '\n'.join(lines)


# =============================================================================
# Documentation Sync Engine
# =============================================================================

class DocSyncEngine:
    """Synchronizes API documentation with code"""
    
    def __init__(self, spec: Dict):
        self.spec = spec
    
    def generate_markdown_docs(self) -> str:
        """Generate Markdown documentation from OpenAPI spec"""
        info = self.spec.get('info', {})
        title = info.get('title', 'API Documentation')
        version = info.get('version', '1.0.0')
        description = info.get('description', '')
        
        lines = [
            f"# {title}",
            "",
            f"**Version:** {version}",
            "",
            f"{description}",
            "",
            "## Table of Contents",
            "",
            "- [Overview](#overview)",
            "- [Authentication](#authentication)",
            "- [Endpoints](#endpoints)",
            "",
            "## Overview",
            "",
            f"Base URL: `http://localhost:8080`",
            "",
            "## Authentication",
            "",
            "<!-- Add authentication details here -->",
            "",
            "## Endpoints",
            "",
        ]
        
        paths = self.spec.get('paths', {})
        
        for path, methods in paths.items():
            for method, operation in methods.items():
                if method in {'get', 'post', 'put', 'delete', 'patch', 'head', 'options'}:
                    lines.extend(self._generate_endpoint_doc(path, method, operation))
        
        lines.extend([
            "",
            "---",
            f"*Generated by APIContract-Forge v{__version__}*",
            "",
        ])
        
        return '\n'.join(lines)
    
    def _generate_endpoint_doc(self, path: str, method: str, operation: Dict) -> List[str]:
        """Generate documentation for a single endpoint"""
        operation_id = operation.get('operationId', '')
        summary = operation.get('summary', 'No summary')
        description = operation.get('description', '')
        
        lines = [
            f"### {method.upper()} {path}",
            "",
            f"**{summary}**",
            "",
        ]
        
        if description:
            lines.extend([description, ""])
        
        # Parameters
        parameters = operation.get('parameters', [])
        if parameters:
            lines.extend([
                "#### Parameters",
                "",
                "| Name | In | Type | Required | Description |",
                "|------|-----|------|----------|-------------|",
            ])
            
            for param in parameters:
                name = param.get('name', '')
                param_in = param.get('in', '')
                param_type = param.get('type', param.get('schema', {}).get('type', 'string'))
                required = 'Yes' if param.get('required', False) else 'No'
                param_desc = param.get('description', '')
                
                lines.append(f"| {name} | {param_in} | {param_type} | {required} | {param_desc} |")
            
            lines.append("")
        
        # Request body
        request_body = operation.get('requestBody', {})
        if request_body:
            lines.extend([
                "#### Request Body",
                "",
                "```json",
                "// Example request body",
                "{}",
                "```",
                "",
            ])
        
        # Responses
        responses = operation.get('responses', {})
        if responses:
            lines.extend([
                "#### Responses",
                "",
            ])
            
            for code, response in responses.items():
                resp_desc = response.get('description', '')
                lines.append(f"- **{code}**: {resp_desc}")
            
            lines.append("")
        
        # Example
        lines.extend([
            "#### Example",
            "",
            "```bash",
            f"curl -X {method.upper()} \\",
            f"  http://localhost:8080{path} \\",
            "  -H 'Content-Type: application/json'",
            "```",
            "",
        ])
        
        return lines
    
    def generate_html_docs(self) -> str:
        """Generate HTML documentation from OpenAPI spec"""
        info = self.spec.get('info', {})
        title = info.get('title', 'API Documentation')
        version = info.get('version', '1.0.0')
        description = info.get('description', '')
        
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - API Documentation</title>
    <style>
        :root {{
            --primary: #2563eb;
            --primary-dark: #1d4ed8;
            --bg: #f8fafc;
            --card: #ffffff;
            --text: #1e293b;
            --text-muted: #64748b;
            --border: #e2e8f0;
            --success: #22c55e;
            --warning: #f59e0b;
            --error: #ef4444;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.6;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 2rem; }}
        header {{
            background: linear-gradient(135deg, var(--primary), var(--primary-dark));
            color: white;
            padding: 3rem 2rem;
            border-radius: 12px;
            margin-bottom: 2rem;
        }}
        header h1 {{ font-size: 2.5rem; margin-bottom: 0.5rem; }}
        header .version {{
            display: inline-block;
            background: rgba(255,255,255,0.2);
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.875rem;
        }}
        .endpoint {{
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 8px;
            margin-bottom: 1.5rem;
            overflow: hidden;
        }}
        .endpoint-header {{
            padding: 1rem 1.5rem;
            background: #f1f5f9;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            gap: 1rem;
        }}
        .method {{
            padding: 0.25rem 0.75rem;
            border-radius: 4px;
            font-weight: 600;
            font-size: 0.875rem;
            text-transform: uppercase;
        }}
        .method.get {{ background: #dbeafe; color: #1e40af; }}
        .method.post {{ background: #dcfce7; color: #166534; }}
        .method.put {{ background: #fef3c7; color: #92400e; }}
        .method.delete {{ background: #fee2e2; color: #991b1b; }}
        .method.patch {{ background: #f3e8ff; color: #6b21a8; }}
        .path {{ font-family: monospace; font-size: 1rem; }}
        .endpoint-body {{ padding: 1.5rem; }}
        .endpoint-body h3 {{ margin-bottom: 1rem; color: var(--text); }}
        .endpoint-body p {{ color: var(--text-muted); margin-bottom: 1rem; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 1rem 0;
        }}
        th, td {{
            text-align: left;
            padding: 0.75rem;
            border-bottom: 1px solid var(--border);
        }}
        th {{ font-weight: 600; color: var(--text-muted); font-size: 0.875rem; }}
        code {{
            background: #f1f5f9;
            padding: 0.125rem 0.375rem;
            border-radius: 4px;
            font-family: monospace;
            font-size: 0.875rem;
        }}
        pre {{
            background: #1e293b;
            color: #e2e8f0;
            padding: 1rem;
            border-radius: 8px;
            overflow-x: auto;
            margin: 1rem 0;
        }}
        pre code {{ background: none; padding: 0; }}
        footer {{
            text-align: center;
            padding: 2rem;
            color: var(--text-muted);
            font-size: 0.875rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{title}</h1>
            <span class="version">v{version}</span>
            <p>{description}</p>
        </header>
'''
        
        paths = self.spec.get('paths', {})
        
        for path, methods in paths.items():
            for method, operation in methods.items():
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    summary = operation.get('summary', 'No summary')
                    description = operation.get('description', '')
                    
                    html += f'''
        <div class="endpoint">
            <div class="endpoint-header">
                <span class="method {method}">{method.upper()}</span>
                <span class="path">{path}</span>
            </div>
            <div class="endpoint-body">
                <h3>{summary}</h3>
                <p>{description}</p>
'''
                    
                    # Parameters table
                    parameters = operation.get('parameters', [])
                    if parameters:
                        html += '''
                <h4>Parameters</h4>
                <table>
                    <thead>
                        <tr><th>Name</th><th>In</th><th>Type</th><th>Required</th><th>Description</th></tr>
                    </thead>
                    <tbody>
'''
                        for param in parameters:
                            name = param.get('name', '')
                            param_in = param.get('in', '')
                            param_type = param.get('type', param.get('schema', {}).get('type', 'string'))
                            required = 'Yes' if param.get('required', False) else 'No'
                            param_desc = param.get('description', '')
                            html += f'<tr><td><code>{name}</code></td><td>{param_in}</td><td>{param_type}</td><td>{required}</td><td>{param_desc}</td></tr>'
                        
                        html += '''
                    </tbody>
                </table>
'''
                    
                    # Example
                    html += f'''
                <h4>Example</h4>
                <pre><code>curl -X {method.upper()} http://localhost:8080{path} \\\
  -H 'Content-Type: application/json'</code></pre>
            </div>
        </div>
'''
        
        html += f'''
        <footer>
            Generated by APIContract-Forge v{__version__}
        </footer>
    </div>
</body>
</html>'''
        
        return html


# =============================================================================
# Change Impact Analyzer
# =============================================================================

class ChangeImpactAnalyzer:
    """Analyzes the impact of API changes"""
    
    def __init__(self, old_spec: Dict, new_spec: Dict):
        self.old_spec = old_spec
        self.new_spec = new_spec
    
    def analyze(self) -> Dict[str, Any]:
        """
        Analyze changes between two API specifications
        
        Returns:
            Dictionary containing change analysis
        """
        changes = {
            'breaking': [],
            'non_breaking': [],
            'deprecated': [],
            'added': [],
            'removed': [],
            'summary': {
                'total_changes': 0,
                'breaking_count': 0,
                'non_breaking_count': 0,
            }
        }
        
        old_paths = self.old_spec.get('paths', {})
        new_paths = self.new_spec.get('paths', {})
        
        # Find added and removed endpoints
        old_endpoints = set()
        new_endpoints = set()
        
        for path, methods in old_paths.items():
            for method in methods:
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    old_endpoints.add(f"{method.upper()} {path}")
        
        for path, methods in new_paths.items():
            for method in methods:
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    new_endpoints.add(f"{method.upper()} {path}")
        
        # Added endpoints
        added = new_endpoints - old_endpoints
        for endpoint in added:
            changes['added'].append({
                'endpoint': endpoint,
                'severity': 'info',
                'message': f'New endpoint added: {endpoint}'
            })
        
        # Removed endpoints (breaking)
        removed = old_endpoints - new_endpoints
        for endpoint in removed:
            changes['breaking'].append({
                'endpoint': endpoint,
                'severity': 'error',
                'message': f'Endpoint removed: {endpoint}'
            })
        
        # Analyze common endpoints for changes
        common = old_endpoints & new_endpoints
        for endpoint in common:
            parts = endpoint.split(' ', 1)
            method = parts[0].lower()
            path = parts[1]
            
            old_op = old_paths[path][method]
            new_op = new_paths[path][method]
            
            self._analyze_operation_changes(changes, endpoint, old_op, new_op)
        
        # Update summary
        changes['summary']['total_changes'] = (
            len(changes['breaking']) + 
            len(changes['non_breaking']) + 
            len(changes['added']) + 
            len(changes['removed'])
        )
        changes['summary']['breaking_count'] = len(changes['breaking'])
        changes['summary']['non_breaking_count'] = len(changes['non_breaking'])
        
        return changes
    
    def _analyze_operation_changes(self, changes: Dict, endpoint: str, old_op: Dict, new_op: Dict):
        """Analyze changes in a single operation"""
        # Check parameter changes
        old_params = {p.get('name'): p for p in old_op.get('parameters', [])}
        new_params = {p.get('name'): p for p in new_op.get('parameters', [])}
        
        # Added required parameters (breaking)
        for name, param in new_params.items():
            if name not in old_params and param.get('required', False):
                changes['breaking'].append({
                    'endpoint': endpoint,
                    'severity': 'error',
                    'message': f'Required parameter added: {name}'
                })
        
        # Removed parameters (breaking)
        for name in old_params:
            if name not in new_params:
                changes['breaking'].append({
                    'endpoint': endpoint,
                    'severity': 'error',
                    'message': f'Parameter removed: {name}'
                })
        
        # Check response changes
        old_responses = old_op.get('responses', {})
        new_responses = new_op.get('responses', {})
        
        # Removed success responses (breaking)
        for code in ['200', '201', '204']:
            if code in old_responses and code not in new_responses:
                changes['breaking'].append({
                    'endpoint': endpoint,
                    'severity': 'error',
                    'message': f'Success response {code} removed'
                })
        
        # Added error responses (non-breaking)
        for code in new_responses:
            if code not in old_responses and code.startswith(('4', '5')):
                changes['non_breaking'].append({
                    'endpoint': endpoint,
                    'severity': 'warning',
                    'message': f'Error response {code} added'
                })
    
    def generate_report(self, changes: Dict) -> str:
        """Generate a human-readable change report"""
        lines = [
            "# API Change Impact Report",
            "",
            f"**Total Changes:** {changes['summary']['total_changes']}",
            f"**Breaking Changes:** {changes['summary']['breaking_count']} 🔴",
            f"**Non-Breaking Changes:** {changes['summary']['non_breaking_count']} 🟡",
            "",
            "## Summary",
            "",
        ]
        
        if changes['breaking']:
            lines.extend([
                "### 🔴 Breaking Changes",
                "",
            ])
            for change in changes['breaking']:
                lines.append(f"- **{change['endpoint']}**: {change['message']}")
            lines.append("")
        
        if changes['added']:
            lines.extend([
                "### 🟢 New Endpoints",
                "",
            ])
            for change in changes['added']:
                lines.append(f"- **{change['endpoint']}**: {change['message']}")
            lines.append("")
        
        if changes['non_breaking']:
            lines.extend([
                "### 🟡 Non-Breaking Changes",
                "",
            ])
            for change in changes['non_breaking']:
                lines.append(f"- **{change['endpoint']}**: {change['message']}")
            lines.append("")
        
        if changes['removed']:
            lines.extend([
                "### ⚫ Removed Endpoints",
                "",
            ])
            for change in changes['removed']:
                lines.append(f"- **{change['endpoint']}**: {change['message']}")
            lines.append("")
        
        lines.extend([
            "---",
            f"*Generated by APIContract-Forge v{__version__}*",
            "",
        ])
        
        return '\n'.join(lines)


# =============================================================================
# CLI Interface
# =============================================================================

class CLI:
    """Command-line interface for APIContract-Forge"""
    
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create argument parser"""
        parser = argparse.ArgumentParser(
            prog='apicontract-forge',
            description='🔧 APIContract-Forge - Lightweight API Contract Testing & Documentation Sync Engine',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog='''
Examples:
  # Validate OpenAPI specification
  apicontract-forge validate spec.yaml

  # Generate contract tests
  apicontract-forge generate-tests spec.yaml --format python --output tests/

  # Generate documentation
  apicontract-forge generate-docs spec.yaml --format markdown --output docs.md

  # Analyze API changes
  apicontract-forge analyze-changes old-spec.yaml new-spec.yaml --output report.md

For more information, visit: https://github.com/gitstq/APIContract-Forge
            '''
        )
        
        parser.add_argument(
            '--version',
            action='version',
            version=f'%(prog)s {__version__}'
        )
        
        parser.add_argument(
            '--no-color',
            action='store_true',
            help='Disable colored output'
        )
        
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Validate command
        validate_parser = subparsers.add_parser(
            'validate',
            help='Validate OpenAPI/Swagger specification'
        )
        validate_parser.add_argument(
            'spec_file',
            help='Path to OpenAPI specification file (JSON or YAML)'
        )
        
        # Generate tests command
        test_parser = subparsers.add_parser(
            'generate-tests',
            help='Generate contract tests from OpenAPI spec'
        )
        test_parser.add_argument(
            'spec_file',
            help='Path to OpenAPI specification file'
        )
        test_parser.add_argument(
            '--format', '-f',
            choices=['python', 'javascript', 'curl'],
            default='python',
            help='Output format for tests (default: python)'
        )
        test_parser.add_argument(
            '--output', '-o',
            help='Output file or directory'
        )
        
        # Generate docs command
        docs_parser = subparsers.add_parser(
            'generate-docs',
            help='Generate documentation from OpenAPI spec'
        )
        docs_parser.add_argument(
            'spec_file',
            help='Path to OpenAPI specification file'
        )
        docs_parser.add_argument(
            '--format', '-f',
            choices=['markdown', 'html'],
            default='markdown',
            help='Output format for documentation (default: markdown)'
        )
        docs_parser.add_argument(
            '--output', '-o',
            help='Output file path'
        )
        
        # Analyze changes command
        analyze_parser = subparsers.add_parser(
            'analyze-changes',
            help='Analyze changes between two API specifications'
        )
        analyze_parser.add_argument(
            'old_spec',
            help='Path to old OpenAPI specification file'
        )
        analyze_parser.add_argument(
            'new_spec',
            help='Path to new OpenAPI specification file'
        )
        analyze_parser.add_argument(
            '--output', '-o',
            help='Output file for change report'
        )
        
        return parser
    
    def run(self, args: Optional[List[str]] = None) -> int:
        """Run CLI with given arguments"""
        parsed_args = self.parser.parse_args(args)
        
        if parsed_args.no_color:
            # Disable colors
            for attr in dir(Colors):
                if not attr.startswith('_'):
                    setattr(Colors, attr, '')
        
        if not parsed_args.command:
            self.parser.print_help()
            return 1
        
        try:
            if parsed_args.command == 'validate':
                return self._cmd_validate(parsed_args)
            elif parsed_args.command == 'generate-tests':
                return self._cmd_generate_tests(parsed_args)
            elif parsed_args.command == 'generate-docs':
                return self._cmd_generate_docs(parsed_args)
            elif parsed_args.command == 'analyze-changes':
                return self._cmd_analyze_changes(parsed_args)
        except Exception as e:
            print(f"{Colors.RED}❌ Error: {e}{Colors.RESET}", file=sys.stderr)
            return 1
        
        return 0
    
    def _load_spec(self, filepath: str) -> Dict:
        """Load OpenAPI specification from file"""
        path = Path(filepath)
        
        if not path.exists():
            raise FileNotFoundError(f"Specification file not found: {filepath}")
        
        content = path.read_text(encoding='utf-8')
        
        # Try JSON first
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Try YAML
        validator = OpenAPIValidator()
        spec = validator._parse_yaml(content)
        if spec is None:
            raise ValueError(f"Unable to parse specification file: {filepath}")
        
        return spec
    
    def _cmd_validate(self, args) -> int:
        """Handle validate command"""
        print(f"{Colors.CYAN}🔍 Validating OpenAPI specification...{Colors.RESET}")
        print(f"{Colors.DIM}File: {args.spec_file}{Colors.RESET}")
        print()
        
        spec = self._load_spec(args.spec_file)
        validator = OpenAPIValidator()
        is_valid, errors, warnings = validator.validate(spec)
        
        if warnings:
            print(f"{Colors.YELLOW}⚠️  Warnings ({len(warnings)}):{Colors.RESET}")
            for warning in warnings:
                print(f"  {warning}")
            print()
        
        if errors:
            print(f"{Colors.RED}❌ Errors ({len(errors)}):{Colors.RESET}")
            for error in errors:
                print(f"  {error}")
            print()
            print(f"{Colors.RED}✗ Validation failed{Colors.RESET}")
            return 1
        
        print(f"{Colors.GREEN}✓ Validation passed{Colors.RESET}")
        
        # Print summary
        info = spec.get('info', {})
        paths = spec.get('paths', {})
        
        endpoint_count = 0
        for path_methods in paths.values():
            for method in path_methods:
                if method in {'get', 'post', 'put', 'delete', 'patch'}:
                    endpoint_count += 1
        
        print()
        print(f"{Colors.CYAN}📊 Specification Summary:{Colors.RESET}")
        print(f"  Title: {info.get('title', 'N/A')}")
        print(f"  Version: {info.get('version', 'N/A')}")
        print(f"  Endpoints: {endpoint_count}")
        
        return 0
    
    def _cmd_generate_tests(self, args) -> int:
        """Handle generate-tests command"""
        print(f"{Colors.CYAN}🧪 Generating contract tests...{Colors.RESET}")
        print(f"{Colors.DIM}File: {args.spec_file}{Colors.RESET}")
        print(f"{Colors.DIM}Format: {args.format}{Colors.RESET}")
        print()
        
        spec = self._load_spec(args.spec_file)
        generator = ContractTestGenerator(spec)
        tests = generator.generate_tests(args.format)
        
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(tests, encoding='utf-8')
            print(f"{Colors.GREEN}✓ Tests written to: {args.output}{Colors.RESET}")
        else:
            print(tests)
        
        return 0
    
    def _cmd_generate_docs(self, args) -> int:
        """Handle generate-docs command"""
        print(f"{Colors.CYAN}📚 Generating documentation...{Colors.RESET}")
        print(f"{Colors.DIM}File: {args.spec_file}{Colors.RESET}")
        print(f"{Colors.DIM}Format: {args.format}{Colors.RESET}")
        print()
        
        spec = self._load_spec(args.spec_file)
        engine = DocSyncEngine(spec)
        
        if args.format == 'markdown':
            docs = engine.generate_markdown_docs()
        else:
            docs = engine.generate_html_docs()
        
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(docs, encoding='utf-8')
            print(f"{Colors.GREEN}✓ Documentation written to: {args.output}{Colors.RESET}")
        else:
            print(docs)
        
        return 0
    
    def _cmd_analyze_changes(self, args) -> int:
        """Handle analyze-changes command"""
        print(f"{Colors.CYAN}📊 Analyzing API changes...{Colors.RESET}")
        print(f"{Colors.DIM}Old spec: {args.old_spec}{Colors.RESET}")
        print(f"{Colors.DIM}New spec: {args.new_spec}{Colors.RESET}")
        print()
        
        old_spec = self._load_spec(args.old_spec)
        new_spec = self._load_spec(args.new_spec)
        
        analyzer = ChangeImpactAnalyzer(old_spec, new_spec)
        changes = analyzer.analyze()
        report = analyzer.generate_report(changes)
        
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report, encoding='utf-8')
            print(f"{Colors.GREEN}✓ Change report written to: {args.output}{Colors.RESET}")
        else:
            print(report)
        
        # Return non-zero if breaking changes found
        if changes['summary']['breaking_count'] > 0:
            return 2
        
        return 0


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Main entry point"""
    cli = CLI()
    sys.exit(cli.run())


if __name__ == '__main__':
    main()
