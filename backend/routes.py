from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}/?authSource=admin"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# INSERT CODE HERE
######################################################################

@app.route("/health", methods=["GET"])
def get_health():
    return jsonify({"status": "OK"}), 200

@app.route("/count")
def count():
    if songs_list:
        return jsonify(count=len(songs_list)), 200

    return {"message": "Internal server error"}, 500

@app.route("/song", methods=["GET"])
def get_songs():
    songs = parse_json(list(db.songs.find({})))
    return jsonify({"songs": songs}), 200

@app.route("/song/<int:id>", methods=["GET"])
def get_song_by_id(id):
    song = db.songs.find_one({"id": id})
    if song:
        return jsonify(parse_json(song)), 200
    return jsonify({"message": "Song not found"}), 404

@app.route("/song", methods=["POST"])
def create_song():
    new_song = request.get_json()
    if any(item["id"] == new_song["id"] for item in songs_list):
        return jsonify({"Message": f"song with id {new_song['id']} already present"}), 302
    songs_list.append(new_song)
    return make_response(jsonify(new_song), 201)

@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    song = db.songs.find_one({"id": id})
    if not song:
        return jsonify({"message": "Song not found"}), 404

    updates = request.get_json(silent=True) or {}
    updates.pop("_id", None)

    db.songs.update_one({"_id": song["_id"]}, {"$set": updates})
    updated_song = db.songs.find_one({"_id": song["_id"]})
    return jsonify(parse_json(updated_song)), 200

@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    result = db.songs.delete_one({"id": id})
    if result.deleted_count == 0:
        return jsonify({"message": "Song not found"}), 404

    return "", 204