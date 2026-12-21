import psycopg

connection = psycopg.connect('dbname=rfq_intel')

cursor = connection.cursor()
cursor.execute("SELECT id, name, doc_type FROM documents")
rows = cursor.fetchall()

print(rows)

