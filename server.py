from flask import Flask, request, send_file
import os
import sqlite3
import requests
import uuid
from requests.auth import HTTPBasicAuth
from datetime import datetime

connection = sqlite3.connect("server.db")

cursor = connection.cursor()

def create_tables():
    connection = sqlite3.connect("server.db")
    cursor = connection.cursor()

    cursor.execute('CREATE TABLE IF NOT EXISTS images (id INTEGER PRIMARY KEY, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, filename TEXT)')
    cursor.execute('CREATE TABLE IF NOT EXISTS tags (imageId INTEGER, tag TEXT, confidence REAL, FOREIGN KEY (imageId) REFERENCES images(id))')
    connection.commit()

    cursor.close()
    connection.close()


app = Flask(__name__)
upload_dir = "Uploads"
create_tables()


@app.route('/api/image', methods=['POST'])
def upload_image():
    connection = sqlite3.connect("server.db")
    cursor = connection.cursor()
    
    if 'file' not in request.files:
        return {"error": "No file part"}, 400

    file = request.files['file']
    filename = str(f"{uuid.uuid4()}.jpg") 
    file_path = os.path.join(upload_dir, filename)

    # Save the file
    file.save(file_path)
    
    with open(file_path, 'rb') as f:
        response = requests.post('https://api.imagga.com/v2/tags', auth=HTTPBasicAuth('acc_be5458c120b040f', 'd277b038f666583603a4fe218056b285'), files={'image': f})
        
    data = response.json()

    cursor.execute("INSERT INTO images (filename) VALUES (?)", (filename,))
    image_id = cursor.lastrowid

    for tag in data['result']['tags']:
        tag_name = tag['tag']['en']
        confidence = tag['confidence']
        cursor.execute("INSERT INTO tags (imageId, tag, confidence) VALUES (?, ?, ?)", (image_id, tag_name, confidence))   

    connection.commit()

    cursor.close()
    connection.close()
    return {
        "message": "File Saved",
        "filename": filename
    } , 200


@app.route('/api/tags')
def get_tags():
    connection = sqlite3.connect("server.db")
    cursor = connection.cursor()

    dateFrom = request.args.get("from")
    dateTo = request.args.get("to")

    if dateFrom == None or dateTo == None:
        tags = cursor.execute("SELECT DISTINCT tag FROM tags").fetchall()
        return tags

    dateFrom2 = datetime.strptime(dateFrom, "%m/%d/%Y")
    dateTo2 = datetime.strptime(dateTo, "%m/%d/%Y")

    dateFrom3 = dateFrom2.strftime("%Y-%m-%d %H:%M:%S")
    dateTo3 = dateTo2.strftime("%Y-%m-%d %H:%M:%S")

    tags = cursor.execute("SELECT DISTINCT tag FROM tags JOIN images ON tags.imageId = images.id WHERE images.timestamp BETWEEN (?) AND (?)", (dateFrom3, dateTo3)).fetchall()

    cursor.close()
    connection.close()
    return {
        "from": dateFrom,
        "to": dateTo,
        "tags": tags
    } , 200


@app.route('/api/personDetected')
def person_detected():
    connection = sqlite3.connect("server.db")
    cursor = connection.cursor()

    dateFrom = request.args.get("from")
    dateTo = request.args.get("to")

    if dateFrom == None or dateTo == None:
        tags = cursor.execute("SELECT DISTINCT tag FROM tags").fetchall()
        return tags

    dateFrom2 = datetime.strptime(dateFrom, "%m/%d/%Y")
    dateTo2 = datetime.strptime(dateTo, "%m/%d/%Y")

    dateFrom3 = dateFrom2.strftime("%Y-%m-%d %H:%M:%S")
    dateTo3 = dateTo2.strftime("%Y-%m-%d %H:%M:%S")

    tags = cursor.execute("SELECT DISTINCT tag FROM tags JOIN images ON tags.imageId = images.id WHERE tags.tag = 'person' AND tags.confidence >= 40 AND images.timestamp BETWEEN (?) AND (?)", (dateFrom3, dateTo3)).fetchall()

    cursor.close()
    connection.close()

    personDetected = False
    
    if len(tags) > 0:
        personDetected = True

    return {
        "from": dateFrom,
        "to": dateTo,
        "personDetected": personDetected
    }


@app.route('/api/popularTags')
def popular_tags():
    connection = sqlite3.connect("server.db")
    cursor = connection.cursor()

    popular_tags = []
    
    for section in cursor.execute("SELECT tag, COUNT(*) AS count FROM tags GROUP BY tag ORDER BY count DESC LIMIT 5").fetchall():
        tag_object = {"tag": section[0], "count": section[1]}
        popular_tags.append(tag_object)
    
    cursor.close()
    connection.close()

    return popular_tags


@app.route('/api/image/<filename>')
def get_image(filename):
    full_filename = f"{upload_dir}/{filename}"
    if not os.path.exists(full_filename):
        return {
            "error": "File doesn't exist"
        } , 404
    return send_file(full_filename)


if __name__ == '__main__':
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)

    app.run(debug=True)
