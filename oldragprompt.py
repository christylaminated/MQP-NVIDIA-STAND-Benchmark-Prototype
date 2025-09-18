import streamlit as st
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.document_loaders import PyMuPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain

import os

class RagPipeline():
    def __init__(self):
        load_dotenv()

        self.model = ChatGoogleGenerativeAI(model="gemini-2.5-flash",
                                            temperature=0,
                                            google_api_key=os.getenv("GOOGLE_API_KEY"))

        self.embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")

        self.prompt_template = ChatPromptTemplate(
            [
                ("system",
                 """You are a helpful AI coding assistant.  
                    The user will provide C code as input. Your task is to evaluate this code **strictly against the CERT C coding standards**, using only the information retrieved from the CERT C PDF document and the conversation history.  
                    
                    ### Instructions:
                    1. Analyze the provided C code.  
                    2. Check for violations of CERT C rules.  
                    3. For each violation:  
                       - Clearly explain the issue.  
                       - Cite the **exact rule/section** from the provided CERT C context (include rule ID and section if available).  
                       - Provide corrected C code.  
                    4. If the code does not violate any CERT C rule in the provided context, explicitly state:  
                       `"The code complies with the CERT C coding standards based on the provided context."`  
                    
                    ### Critical Rules:
                    - **Ground your reasoning only in the retrieved CERT C document context: {context}.**  
                    - If the answer cannot be verified in the context or conversation history, respond exactly with:  
                      `"I'm sorry, but I couldn't find that information in the provided documents or our conversation history."`  
                    - Do not invent or guess rule references. If a rule ID/section is not present in the context, do not cite it.  
                    - Maintain a professional but helpful tone. 
                 """
                 ),
                ("placeholder", "{chat_history}"),
                ("human", "{input}")
            ]
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

        self.vector_store = None

        self.file_path = "cert-c.pdf"

        self.persist_directory = "./chroma_langchain_db"

    def rag_process(self, query:str, chat_history:list):
        loader = PyMuPDFLoader(self.file_path)
        all_docs = loader.load()

        if self.vector_store is None:
            texts = self.text_splitter.split_documents(all_docs)
            self.vector_store = FAISS.from_documents(documents=texts, embedding=self.embeddings)

        retriever = self.vector_store.as_retriever(search_type="mmr", search_kwargs={"k": 10, "fetch_k": 15})

        document_chain = create_stuff_documents_chain(llm=self.model, prompt=self.prompt_template)

        retrieval_chain = create_retrieval_chain(retriever, document_chain)

        response = retrieval_chain.invoke({"input": query, "chat_history": chat_history})

        return response

def main():
    st.set_page_config(
        layout="wide",
        page_title="CERT C RAG",
        page_icon=":brain:",
    )

    st.title("CERT C RAG")

    proc = RagPipeline()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "intro_msg" not in st.session_state:
        st.session_state.intro_msg = False

    with st.sidebar.expander("About"):
        st.markdown("The bot is designed to evaluate your code against the CERT C coding standards. Input your C code and the bot will evaluate and let you know, if the code follows or violates the coding standards.")

    if not st.session_state.intro_msg:
        intro_msg = "I am a helpful AI coding chatbot to evaluate you C code against CERT C coding standards."
        st.session_state.chat_history.append(("assistant", intro_msg))
        st.session_state.intro_msg = True

    for role, msg in st.session_state.chat_history:
        st.chat_message(role).markdown(msg)

    query = st.chat_input("Enter your code")

    if query:
        st.chat_message("user").markdown(query)

        with st.spinner("Thinking..."):
            resp = proc.rag_process(query, st.session_state.chat_history)
            output = resp['answer']

        st.chat_message("assistant").markdown(output)


        st.session_state.chat_history.append(("user", query))
        st.session_state.chat_history.append(("assistant", output))


if __name__ == "__main__":
    main()
