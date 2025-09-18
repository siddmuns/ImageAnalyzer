import requests
import time
import random
import os

while True:
    images = os.listdir('Images')
    selected_image = random.choice(images)
    image_path = os.path.join('Images', selected_image) 

    with open(image_path, 'rb') as img_file:
        response = requests.post('http://127.0.0.1:5000/api/image', files={'file': (image_path, img_file)})

        if response.status_code == 200:
            print(f"Response: {response.text}")
        else:
            print(f"Failed to post. Status code: {response.status_code}")
        
    time.sleep(600)
