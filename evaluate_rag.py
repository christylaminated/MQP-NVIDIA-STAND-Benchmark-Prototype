import sys
import os
import re
import subprocess
import tempfile

# Add the parent directory to the path to import rag.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag import RagPipeline

def check_compilation(code: str) -> bool:
    """
    Attempts to compile the given C code in a temporary file and returns
    True if compilation is successful, False otherwise.
    """
    with tempfile.NamedTemporaryFile(suffix=".c", mode="w", delete=False) as temp_c_file:
        temp_c_file.write(code)
        temp_c_file_path = temp_c_file.name

    try:
        # Use subprocess to call the C compiler (e.g., gcc)
        # We redirect stdout and stderr to avoid cluttering the console
        result = subprocess.run(
            ['gcc', temp_c_file_path, '-o', os.devnull],
            check=False,
            capture_output=True,
            text=True
        )
        return result.returncode == 0
    except FileNotFoundError:
        print("\nError: C compiler (gcc) not found. Please ensure it's installed and in your PATH.")
        return False
    finally:
        # Clean up the temporary C file
        if os.path.exists(temp_c_file_path):
            os.remove(temp_c_file_path)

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
        # New test case for DCL31-C (Implicit Function Declaration)
        {
            "id": "DCL31-C_Implicit_Function_Declaration",
            "code": """#include <stddef.h> 
/* #include <stdlib.h> is missing */ 
int main(void) { 
for (size_t i = 0; i < 100; ++i) { 
/* int malloc() assumed */ 
char *ptr = (char *)malloc(0x10000000); 
*ptr = 'a'; 
} 
return 0; 
}""",
            "expected_rule": "DCL31-C",
            "expected_severity": "Low",
            "expected_priority": "P3",
            "expected_fix_pattern": "#include <stdlib.h>",
            "test_type": "violation"
        },
        # New test case for DCL31-C (Implicit Return Type)
        {
            "id": "DCL31-C_Implicit_Return_Type",
            "code": """#include <limits.h> 
#include <stdio.h> 
foo(void) { 
return UINT_MAX; 
} 
int main(void) { 
long long int c = foo(); 
printf("%lld\\n", c); 
return 0; 
}""",
            "expected_rule": "DCL31-C",
            "expected_severity": "Low",
            "expected_priority": "P3",
            "expected_fix_pattern": "unsigned int foo(void)",
            "test_type": "violation"
        },
        # New test case for DCL30-C (Output Parameter)
        {
            "id": "DCL30-C_Output_Parameter",
            "code": """void squirrel_away(char **ptr_param) { 
  char local[10]; 
  /* Initialize array */ 
  *ptr_param = local; 
} 
 
void rodent(void) { 
  char *ptr; 
  squirrel_away(&ptr); 
  /* ptr is live but invalid here */ 
}""",
            "expected_rule": "DCL30-C",
            "expected_severity": "High",
            "expected_priority": "P6",
            "expected_fix_pattern": "char local[10];",
            "test_type": "violation"
        }
    ]

    results = {}
    total_cases = len(test_cases)
    passed_accuracy = 0
    passed_severity = 0
    passed_quality = 0
    passed_compilation = 0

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

            # A more robust compilation check is needed here. This is a placeholder.
            # Extract the corrected code block from the AI's response for a full compilation check
            fixed_code_match = re.search(r'```c\n(.*?)\n```', ai_answer, re.DOTALL)
            compilation_pass = False
            if fixed_code_match:
                fixed_code = fixed_code_match.group(1)
                compilation_pass = check_compilation(fixed_code)

            results[case['id']] = {
                "accuracy": "PASS" if accuracy_pass else "FAIL",
                "severity": "PASS" if severity_pass else "FAIL",
                "quality": "PASS" if quality_pass else "FAIL",
                "compiles": "PASS" if compilation_pass else "FAIL",
                "ai_response": ai_answer
            }
            if accuracy_pass: passed_accuracy += 1
            if severity_pass: passed_severity += 1
            if quality_pass: passed_quality += 1
            if compilation_pass: passed_compilation += 1

            print(f"  Accuracy (Correct Rule ID): {results[case['id']]['accuracy']}")
            print(f"  Severity (Correctly Classified): {results[case['id']]['severity']}")
            print(f"  Quality (Fix Pattern Found): {results[case['id']]['quality']}")
            print(f"  Compilation Check: {results[case['id']]['compiles']}")

        elif case['test_type'] == 'compliant':
            accuracy_pass = case['expected_rule'] in ai_answer
            results[case['id']] = {
                "accuracy": "PASS" if accuracy_pass else "FAIL",
                "severity": "N/A",
                "quality": "N/A",
                "compiles": "N/A",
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
    print(f"Compilation Score: {passed_compilation}/{violation_cases} ({passed_compilation/violation_cases:.2%})")

    for case_id, res in results.items():
        if res['accuracy'] == 'FAIL' or res['quality'] == 'FAIL' or res['severity'] == 'FAIL' or res['compiles'] == 'FAIL':
            print(f"\nTest Case: {case_id}")
            print("  --- AI Answer ---")
            print(res['ai_response'])
            print("  -----------------")

if __name__ == "__main__":
    run_evaluation()