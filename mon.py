from pymongo import MongoClient

uri = "mongodb+srv://akshatjain9989_db_user:Test123456@laptopmarketplace.cshmkpx.mongodb.net/?retryWrites=true&w=majority&appName=laptopmarketplace"

try:
    client = MongoClient(uri)
    print(client.admin.command("ping"))
    print("Connected Successfully")
except Exception as e:
    print("ERROR:", e)