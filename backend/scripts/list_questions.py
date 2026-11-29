import getpass

from app.database import connect_to_database



with connect_to_database() as connection:
    with connection.cursor() as cursor:
        cursor.execute("SELECT id, question_text FROM questions")
        questions = cursor.fetchall()

for question in questions:
    print(question)