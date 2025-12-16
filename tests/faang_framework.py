"""
FAANG Test Framework v2.0 - SIMPLE AND WORKING
No fancy colors, just solid test registration and execution.
"""

import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Callable
from dataclasses import dataclass
from enum import Enum

# ============ CORE DATA STRUCTURES ============

class TestResult(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"

@dataclass
class TestCase:
    name: str
    module: str
    function: str
    description: str
    category: str
    priority: int
    
    def __str__(self):
        return f"{self.category}.{self.name}"

@dataclass
class TestResultDetail:
    test_case: TestCase
    result: TestResult
    execution_time: float
    error_message: str = ""
    stack_trace: str = ""
    
    def is_passed(self):
        return self.result == TestResult.PASSED

# ============ TEST REGISTRY ============

class TestRegistry:
    """Simple test registry - SINGLETON"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.test_cases = []
        return cls._instance
    
    def register(self, test_case: TestCase):
        """Register a test case"""
        self.test_cases.append(test_case)
    
    def clear(self):
        """Clear all registered tests"""
        self.test_cases.clear()
    
    def get_all(self):
        """Get all test cases"""
        return self.test_cases.copy()
    
    def get_by_category(self, category: str):
        """Get tests by category"""
        return [tc for tc in self.test_cases if tc.category == category]

# ============ TEST RUNNER ============

class TestRunner:
    """Simple test runner"""
    
    def __init__(self):
        self.registry = TestRegistry()
        self.results = []
    
    def execute_test(self, test_func: Callable, test_case: TestCase) -> TestResultDetail:
        """Execute a single test"""
        start_time = time.time()
        
        try:
            test_func()
            execution_time = time.time() - start_time
            
            return TestResultDetail(
                test_case=test_case,
                result=TestResult.PASSED,
                execution_time=execution_time
            )
            
        except AssertionError as e:
            execution_time = time.time() - start_time
            return TestResultDetail(
                test_case=test_case,
                result=TestResult.FAILED,
                execution_time=execution_time,
                error_message=str(e),
                stack_trace=self._get_stack_trace()
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            return TestResultDetail(
                test_case=test_case,
                result=TestResult.ERROR,
                execution_time=execution_time,
                error_message=str(e),
                stack_trace=self._get_stack_trace()
            )
    
    def _get_stack_trace(self) -> str:
        """Get formatted stack trace"""
        import traceback
        return traceback.format_exc()
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all registered tests"""
        print("=" * 70)
        print("🚀 MEDUSA V2.7 - FAANG TEST SUITE")
        print("=" * 70)
        
        total_tests = len(self.registry.test_cases)
        print(f"📊 Total Tests Registered: {total_tests}")
        
        # Sort by priority then category
        sorted_tests = sorted(
            self.registry.test_cases,
            key=lambda x: (x.priority, x.category)
        )
        
        # Group by category
        categories = sorted(set(tc.category for tc in sorted_tests))
        
        for category in categories:
            category_tests = [tc for tc in sorted_tests if tc.category == category]
            print(f"\n📁 {category.upper()} TESTS ({len(category_tests)})")
            print("-" * 50)
            
            for test_case in category_tests:
                test_func = self._get_test_function(test_case)
                if test_func:
                    result = self.execute_test(test_func, test_case)
                    self.results.append(result)
                    
                    # Print result
                    status = "✅" if result.is_passed() else "❌"
                    print(f"  {status} {test_case.name}")
                    print(f"     {test_case.description}")
                    print(f"     Time: {result.execution_time:.3f}s")
                    
                    if not result.is_passed():
                        print(f"     Error: {result.error_message[:100]}...")
                else:
                    print(f"  ⚠️ Test function not found: {test_case}")
        
        # Generate report
        return self._generate_report()
    
    def _get_test_function(self, test_case: TestCase) -> Callable:
        """Get test function by importing module"""
        try:
            module = __import__(test_case.module, fromlist=[test_case.function])
            return getattr(module, test_case.function)
        except (ImportError, AttributeError) as e:
            print(f"  ⚠️ Failed to import {test_case.module}.{test_case.function}: {e}")
            return None
    
    def _generate_report(self) -> Dict[str, Any]:
        """Generate test report"""
        passed = sum(1 for r in self.results if r.is_passed())
        failed = sum(1 for r in self.results if r.result == TestResult.FAILED)
        errors = sum(1 for r in self.results if r.result == TestResult.ERROR)
        total = len(self.results)
        
        success_rate = (passed / total * 100) if total > 0 else 0
        
        report = {
            "summary": {
                "total_tests": total,
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "success_rate": success_rate,
                "execution_time": sum(r.execution_time for r in self.results)
            },
            "details": [
                {
                    "test": str(r.test_case),
                    "result": r.result.value,
                    "time": r.execution_time,
                    "error": r.error_message[:100] if r.error_message else ""
                }
                for r in self.results
            ]
        }
        
        # Print summary
        print("\n" + "=" * 70)
        print("📊 TEST EXECUTION SUMMARY")
        print("=" * 70)
        print(f"✅ Passed: {passed}/{total} ({success_rate:.1f}%)")
        print(f"❌ Failed: {failed}/{total}")
        print(f"⚠️  Errors: {errors}/{total}")
        print(f"⏱️  Total Time: {report['summary']['execution_time']:.2f}s")
        
        # Critical failures
        if failed > 0 or errors > 0:
            print("\n🚨 CRITICAL ISSUES FOUND:")
            for result in self.results:
                if not result.is_passed():
                    print(f"  ❌ {result.test_case.name}: {result.error_message[:100]}")
        
        return report

# ============ GLOBAL INSTANCES ============

_registry = TestRegistry()
_runner = TestRunner()

def get_test_runner() -> TestRunner:
    """Get global test runner"""
    return _runner

def get_test_registry() -> TestRegistry:
    """Get global test registry"""
    return _registry

# ============ TEST DECORATOR ============

def test_case(name: str, description: str, category: str = "general", priority: int = 3):
    """
    Decorator to register test cases.
    Usage:
        @test_case(name="Test Name", description="Test description", category="config", priority=1)
        def test_function():
            assert 1 + 1 == 2
    """
    def decorator(func):
        # Use the module where function is defined
        module = func.__module__
        
        # Create test case
        tc = TestCase(
            name=name,
            module=module,
            function=func.__name__,
            description=description,
            category=category,
            priority=priority
        )
        
        # Register test
        _registry.register(tc)
        
        # Store reference
        func._test_case = tc
        
        return func
    return decorator

# ============ MAIN RUNNER ============

def main():
    """Main entry point"""
    runner = get_test_runner()
    
    # Check if any tests are registered
    if len(runner.registry.test_cases) == 0:
        print("⚠️ No tests registered. Make sure to import test modules.")
        return
    
    # Run tests
    report = runner.run_all_tests()
    
    # Exit with appropriate code
    if report['summary']['success_rate'] == 100.0:
        print("\n🎉 ALL TESTS PASSED! System is FAANG Standard ready.")
        sys.exit(0)
    else:
        print(f"\n❌ Tests failed. Success rate: {report['summary']['success_rate']:.1f}%")
        sys.exit(1)

if __name__ == "__main__":
    main()
