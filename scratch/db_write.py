import psycopg

connection = psycopg.connect("dbname=rfq_intel")

cursor = connection.cursor()
cursor.execute(
    "INSERT INTO documents (name, doc_type) VALUES (%s, %s)",
    ("invoice_test.pdf", "invoice"),
)
connection.commit()

cursor.execute("SELECT id, name, doc_type FROM documents")
rows = cursor.fetchall()
print(rows)