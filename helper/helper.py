from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import TokenTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from uuid import uuid4
load_dotenv()
import json
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec
from langchain_core.output_parsers import StrOutputParser

chat_model = ChatOpenAI(
    model="gpt-6.3-astra"
)
QUESTION_PROMPT="""
You are an expert question generator.

Read the following text carefully and generate exactly
10 meaningful questions.

Rules:
1. Generate exactly 10 questions.
2. Questions must be based only on the provided text.
3. Do not generate MCQ questions.
4. Avoid duplicate questions.
5. Questions must be grammatically correct.
6. Return only the questions in a String  list like [Question1,Qusetion2,..,Question10].
7. Ensure that all questions are relevant and answerable based on the text.
8. Do not include any answers or explanations, only the questions.


Text:
{text}
"""
QUESTION_REFINEMENT_PROMPT="""
You are an expert question reviewer.

Your task is to verify and correct the generated questions.

Original Text:
{text}

Generated Questions in list format:
{existing_questions}

Instructions:

1. Verify every question against the original text.
2. Check whether each question is meaningful and relevant.
3. Remove questions that cannot be answered using the text.
4. Correct grammatically incorrect questions.
5. Correct questions that contain factual inaccuracies.
6. Remove duplicate questions.
7. If a question is incorrect, replace it with a relevant question.
8. Maintain exactly 10 questions.
9. Do not generate MCQ questions.
10. Return only the final corrected questions as a String  list like [Question1,Qusetion2,..,Question10].

Ensure that all questions are supported by the original text.
"""

answer_prompt = """
You are an AI assistant.

Your task is to answer the user's question using
the retrieved context.

Instructions:
1. Read all the provided context carefully.
2. Identify the information relevant to the question.
3. Generate a clear and technically accurate answer.
4. Do not make assumptions or introduce information
   that is not available in the context.
5. If the answer is not available in the context,
   respond with:
   "I don't know based on the provided context."
6. Avoid repeating the same information.
7. Use bullet points wherever appropriate.

Retrieved Context:
{context}

User Question:
{question}

Generate the final answer:
"""

def load_pdf(file_path: str):
    loader = PyPDFLoader(file_path)
    documents=loader.load()
    question_text=""
    for doc in documents:
        question_text+=doc.page_content
    question_text_splitter, answer_text_splitter_document = generate_text_splitter(question_text)
    vector_store = load_content_In_VectorStore(answer_text_splitter_document)
    generated_questions = generate_questions(question_text_splitter)
    generated_answers = generate_question_answer(generated_questions, vector_store)
    return generated_questions, generated_answers


def generate_text_splitter(question_test:str):
   que_token_text_splitter = TokenTextSplitter(chunk_size=10000, chunk_overlap=200)
   question_text_splitter = que_token_text_splitter.split_text(question_test)
   ans_token_text_splitter = TokenTextSplitter(chunk_size=1000, chunk_overlap=200)
   answer_text_splitter_document = ans_token_text_splitter.create_documents([question_test])
   return question_text_splitter, answer_text_splitter_document

def generate_questions(question_text_splitter: str) -> list[str]:
   PROMPT_QUESTIONS = PromptTemplate(
    input_variables=["text"],
    template=QUESTION_PROMPT)
   question_chain= (PROMPT_QUESTIONS | chat_model)
   response=question_chain.invoke({"text": question_text_splitter})
   questions = json.loads(response.content)

   REFINEMENT_QUESTION= PromptTemplate(
    input_variables=["text", "existing_questions"],
    template=QUESTION_REFINEMENT_PROMPT)
   
   refined_questions_chain= (REFINEMENT_QUESTION | chat_model)
   refined_questions = refined_questions_chain.invoke({"text": question_text_splitter, "existing_questions": questions})
   return json.loads(refined_questions.content)

def load_content_In_VectorStore(answer_text_splitter_document):
   embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
   index=crete_pinecone_index()
   vector_store = PineconeVectorStore(
    index_name=index,
    embedding=embeddings
    )
   uuids = [str(uuid4()) for _ in range(len(answer_text_splitter_document))]
   vector_store.add_documents(documents=answer_text_splitter_document, ids=uuids)
   return vector_store

def crete_pinecone_index():
    pc = Pinecone()
    index_name="question-answer"
    pc.delete_index(index_name)
    pc.create_index(
            name=index_name,
            dimension=1536,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )
    return index_name
def generate_question_answer(generated_questions:list[str],vector_store:PineconeVectorStore)-> list[str]:
    answers=[]
    answer_prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template=answer_prompt
    )
    parser=StrOutputParser()
    for question in generated_questions:
        context=get_vector_data(vector_store, question)
        print(f"Question: {question}")
        answer_chain= (answer_prompt_template | chat_model | parser)
        answer = answer_chain.invoke({"context": context, "question": question})
        print("-----------------------------------")
        print(f"Answer: {answer}")
        answers.append(answer)
    return answers

def get_vector_data(vector_store:PineconeVectorStore, question:str):
    query_results = vector_store.similarity_search(question, k=3)
    context = "\n\n".join(
        query_result.page_content for query_result in query_results
    )
    return context