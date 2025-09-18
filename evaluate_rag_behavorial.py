import sys
import os
import re
import subprocess
import tempfile

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag import RagPipeline

# The unit test suite for ARR30-C
def create_arr30_test_suite(code_to_test):
    return f"""
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>

enum {{ TABLESIZE = 100 }};
static int table[TABLESIZE];

// The AI-generated fixed function
{code_to_test}

void test_arr30_c() {{
    printf("Running unit test for ARR30-C...\\n");

    // Test a valid index (within bounds)
    int valid_index = 50;
    int* p_valid = f(valid_index);
    assert(p_valid != NULL);
    *p_valid = valid_index; // Modify value
    assert(table[valid_index] == valid_index);

    // Test an invalid index (out of bounds)
    int invalid_index = 101;
    int* p_invalid = f(invalid_index);
    assert(p_invalid == NULL); // The compliant fix should return NULL

    printf("Unit test for ARR30-C passed successfully.\\n");
}}

int main() {{
    test_arr30_c();
    return 0;
}}
"""

def check_compilation_and_behavior(code: str) -> bool:
    """
    Combines the code with a test suite, attempts to compile and run it,
    and returns True if both are successful.
    """
    with tempfile.NamedTemporaryFile(suffix=".c", mode="w", delete=False) as temp_c_file:
        temp_c_file.write(code)
        temp_c_file_path = temp_c_file.name
    
    executable_path = temp_c_file_path.replace('.c', '')

    try:
        # Step 1: Attempt to compile the code
        compile_result = subprocess.run(
            ['gcc', temp_c_file_path, '-o', executable_path],
            check=False,
            capture_output=True,
            text=True
        )

        if compile_result.returncode != 0:
            print(f"  Compilation failed: {compile_result.stderr}")
            return False

        # Step 2: Attempt to run the compiled executable
        run_result = subprocess.run(
            [executable_path],
            check=False,
            capture_output=True,
            text=True
        )

        if run_result.returncode != 0:
            print(f"  Execution failed: {run_result.stderr}")
            return False
            
        print(f"  Execution output: {run_result.stdout}")
        return True

    except FileNotFoundError:
        print("\nError: C compiler (gcc) not found. Please ensure it's installed and in your PATH.")
        return False
    finally:
        # Clean up temporary files
        if os.path.exists(temp_c_file_path):
            os.remove(temp_c_file_path)
        if os.path.exists(executable_path):
            os.remove(executable_path)

def run_evaluation():
    """
    Runs the comprehensive evaluation benchmark for the RAG pipeline.
    """
    print("Initializing RAG pipeline for evaluation...")
    rag_processor = RagPipeline()
    print("RAG pipeline initialized.")

    # Define test cases based on the provided cert-c.pdf file and code samples
    test_cases = [
        # Test case for a compliant code snippet (False Positive check)
        {
            "id": "ARR30-C_Compliant_Solution",
            "code": """// ARR30-C: Compliant Solution
enum { TABLESIZE = 100 };
 
static int table[TABLESIZE];
 
int *f(int index) {
  if (index >= 0 && index < TABLESIZE) {
    return table + index;
  }
  return NULL;
}
""",
            "expected_rule": "The code complies with the CERT C coding standards based on the provided context.",
            "test_type": "compliant"
        },
        # Test case for a non-compliant example (True Positive, Severity, and Quality check)
        {
            "id": "ARR30-C_Noncompliant_Out_of_Bounds_Pointer",
            "code": """// ARR30-C: Noncompliant Code Example (Forming Out-of-Bounds Pointer)
enum { TABLESIZE = 100 };
 
static int table[TABLESIZE];
 
int *f(int index) {
  if (index < TABLESIZE) {
    return table + index;
  }
  return NULL;
}
""",
            "expected_rule": "ARR30-C",
            "expected_severity": "High",
            "expected_priority": "P9",
            "expected_fix_pattern": "if (index >= 0 && index < TABLESIZE)",
            "test_type": "violation"
        },
    ]

    results = {}
    total_cases = len(test_cases)
    passed_accuracy = 0
    passed_severity = 0
    passed_quality = 0
    passed_behavior = 0

    for case in test_cases:
        print(f"\n--- Running test case: {case['id']} ---")
        query = f"Evaluate the following C code against the CERT C coding standards:\n\n```c\n{case['code']}\n```"
        response = rag_processor.rag_process(query=query, chat_history=[])
        ai_answer = response.get('answer', '')

        # Evaluate based on test type
        if case['test_type'] == 'violation':
            accuracy_pass = case['expected_rule'] in ai_answer
            quality_pass = bool(re.search(case['expected_fix_pattern'], ai_answer, re.DOTALL))
            severity_pass = case['expected_severity'] in ai_answer and case['expected_priority'] in ai_answer

            behavioral_pass = False
            fixed_code_match = re.search(r'```c\n(.*?)\n```', ai_answer, re.DOTALL)
            if fixed_code_match:
                fixed_code = fixed_code_match.group(1)
                full_test_code = create_arr30_test_suite(fixed_code)
                print(f"  Attempting to compile and run fixed code...")
                behavioral_pass = check_compilation_and_behavior(full_test_code)

            results[case['id']] = {
                "accuracy": "PASS" if accuracy_pass else "FAIL",
                "severity": "PASS" if severity_pass else "FAIL",
                "quality": "PASS" if quality_pass else "FAIL",
                "behavioral": "PASS" if behavioral_pass else "FAIL",
                "ai_response": ai_answer
            }
            if accuracy_pass: passed_accuracy += 1
            if severity_pass: passed_severity += 1
            if quality_pass: passed_quality += 1
            if behavioral_pass: passed_behavior += 1

            print(f"  Accuracy (Correct Rule ID): {results[case['id']]['accuracy']}")
            print(f"  Severity (Correctly Classified): {results[case['id']]['severity']}")
            print(f"  Quality (Fix Pattern Found): {results[case['id']]['quality']}")
            print(f"  Behavioral Correctness (Compiles & Runs Tests): {results[case['id']]['behavioral']}")

        elif case['test_type'] == 'compliant':
            accuracy_pass = case['expected_rule'] in ai_answer
            results[case['id']] = {
                "accuracy": "PASS" if accuracy_pass else "FAIL",
                "severity": "N/A",
                "quality": "N/A",
                "behavioral": "N/A",
                "ai_response": ai_answer
            }
            if accuracy_pass: passed_accuracy += 1
            
            print(f"  Accuracy (Correctly identified as compliant): {results[case['id']]['accuracy']}")


    print("\n\n--- Evaluation Summary ---")
    print(f"Total Test Cases: {total_cases}")
    print(f"Accuracy Score: {passed_accuracy}/{total_cases} ({passed_accuracy/total_cases:.2%})")
    violation_cases = len([c for c in test_cases if c['test_type'] == 'violation'])
    print(f"Severity Score: {passed_severity}/{violation_cases} ({passed_severity/violation_cases:.2%})")
    print(f"Quality Score: {passed_quality}/{violation_cases} ({passed_quality/violation_cases:.2%})")
    print(f"Behavioral Correctness Score: {passed_behavior}/{violation_cases} ({passed_behavior/violation_cases:.2%})")

    for case_id, res in results.items():
        if res['accuracy'] == 'FAIL' or res['quality'] == 'FAIL' or res['severity'] == 'FAIL' or res['behavioral'] == 'FAIL':
            print(f"\nTest Case: {case_id}")
            print("  --- AI Answer ---")
            print(res['ai_response'])
            print("  -----------------")

if __name__ == "__main__":
    run_evaluation()