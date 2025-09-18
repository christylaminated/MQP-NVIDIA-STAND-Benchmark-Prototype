# MQP - NVIDIA STAND  

## CERT C RAG PROTOTYPE +  EVALUATION BENCHMARK 

### Instructions To Run Rag Prototype
1. pip install all the libraries from requirements.txt file
2. Generate a Google Gemini API key and save in a .env file with variable name: GOOGLE_API_KEY
3. Run the program using the command: streamlit run rag.py

### Evaluation Benchmark
The project also includes a robust evaluation framework to test the performance of the RAG prototype. This is separate from the Streamlit application and is run via command-line scripts.

#### Evaluation Scripts
* **`evaluate_rag.py`:** This script performs **static evaluation checks**. It verifies the AI's accuracy in identifying CERT C rules, correctly classifying severity, and providing plausible fix patterns. This is a foundational check to ensure the AI's output is syntactically sound and aligns with the standards.
* **`evaluate_rag_behavorial.py`:** This is a more advanced evaluation script that includes **dynamic testing** for **behavioral correctness**. It compiles and runs the AI's fixed code with a unit test to verify that the fix not only compiles but also truly resolves the underlying bug, ensuring functional correctness.

#### Test Cases
* **`c0.c`:** Contains a compliant C code snippet used to test for **false positives**. The AI should correctly identify this code as compliant.
* **`nc0.c`:** Contains a non-compliant C code snippet used to test for **true positives** and evaluate the quality and severity of the AI's fix.

#### Supporting Files
* **`rag.py`:** The main RAG pipeline that handles document retrieval, text splitting, and code evaluation.
* **`oldragprompt.py`:** An older version of the `rag.py` file with a different prompt template that does not request severity and priority.
* **`cert-c.pdf`:** The CERT C coding standards document, which serves as the knowledge base for the RAG pipeline.
* **`test.md`:** A markdown file containing additional C code snippets for testing.
* **`extract_pdf.py`:** A utility script to demonstrate how the PDF text can be extracted.

#### Instructions To Run Evaluation Benchmark
1. pip install all the libraries from requirements.txt file
2. Generate a Google Gemini API key and save in a .env file with variable name: GOOGLE_API_KEY
3. Run the program using the command: python evaluate_rag.py or python evaluate_rag_behavorial.py