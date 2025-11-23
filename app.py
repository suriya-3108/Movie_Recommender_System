from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import json
import os
from recommender import HybridRecommender  # Ensure this path is correct

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Required for session management
playlists = {}

# File paths for data
MOVIES_FILE = os.path.join('data', 'movies.json')
USERS_FILE = os.path.join('data', 'users.json')
PLAYLISTS_FILE = os.path.join('data', 'playlists.json')

def load_data(file):
    if os.path.exists(file):
        with open(file, 'r') as f:
            return json.load(f)
    return []

def save_data(file, data):
    with open(file, 'w') as f:
        json.dump(data, f, indent=4)

def load_users():
    # Make sure the file path matches the location of your users data
    try:
        with open('data/users.json', 'r') as file:
            users_data = json.load(file)
        return users_data
    except FileNotFoundError:
        print("Users data file not found.")
        return []
    except json.JSONDecodeError:
        print("Error decoding users data file.")
        return []
    
# Initialize recommender system
movies_data = load_data(MOVIES_FILE)
users_data = load_data(USERS_FILE)
recommender = HybridRecommender(movies_data, users_data)  # Initialize your recommender

def get_movie_by_id(movie_id):
    # Load the movies from the data file (or wherever your movie data is stored)
    movies = load_data(MOVIES_FILE)
    
    # Find and return the movie with the given ID
    movie = next((m for m in movies if m['id'] == movie_id), None)
    
    if movie and 'user_ratings' not in movie:
        movie['user_ratings'] = []  # Initialize 'user_ratings' if it doesn't exist
    
    return movie

# Load the ratings from the users.json file
def load_ratings():
    try:
        with open("users.json", "r") as f:
            return json.load(f)  # Load the users data (including ratings)
    except FileNotFoundError:
        return {}

# Save the ratings back to the users.json file
def save_ratings(users):
    with open("users.json", "w") as f:
        json.dump(users, f, indent=4)

# Example function to get the rating of a movie by a user
def get_user_rating(movie_id, username):
    ratings = load_ratings()  # Load ratings from file
    if username in ratings and movie_id in ratings[username]:
        return ratings[username][movie_id]
    return None  # If no rating is found

# Load movies from a JSON file

def load_movies():
    # Get the absolute path to the 'data/movies.json' file
    path = os.path.join(os.path.dirname(__file__), 'data', 'movies.json')

    with open(path, 'r') as file:
        movies = json.load(file)
    return movies

# Search movies by title (you can expand this to other attributes like genre)
def search_movies(query):
    query = query.lower()
    movies = load_movies()  # Load all movies
    matched_movies = [movie for movie in movies if query in movie['name'].lower()]
    return matched_movies

# Function to update or add a user's rating for a movie
def set_user_rating(movie_id, username, rating_value):
    users = load_ratings()  # Load users data from the file
    if username not in users:
        users[username] = {'ratings': {}}  # Create a new user entry if not exists
    if 'ratings' not in users[username]:
        users[username]['ratings'] = {}  # Ensure the ratings dictionary exists
    users[username]['ratings'][movie_id] = rating_value  # Update the movie rating
    save_ratings(users)  # Save the updated users data back to the file

# Update user rating function (fixing the logic)
def update_user_rating(movie_id, username, rating):
    try:
        # Load the current user ratings from the JSON file
        with open('users.json', 'r') as f:
            users_data = json.load(f)
        
        # Check if the file has valid data
        print("Loaded users data:", users_data)

    except FileNotFoundError:
        print("File not found. Initializing empty data.")
        users_data = []

    if not isinstance(users_data, list):
        print("Error: The data in the JSON file is not a list. Data:", users_data)
        return

    # Find the user by username
    user = next((user for user in users_data if user.get('username') == username), None)
    print(f"Looking for user {username}: {'Found' if user else 'Not found'}")

    if user:
        print(f"User {username} found.")
        # Find if the movie has already been rated
        movie_rating = next((r for r in user.get('rated_movies', []) if r.get('movie_id') == movie_id), None)

        if movie_rating:
            # Update the existing rating
            print(f"Movie {movie_id} already rated. Updating from {movie_rating['rating']} to {rating}.")
            movie_rating['rating'] = rating
        else:
            # Add a new rating if not already rated
            print(f"Movie {movie_id} not rated. Adding new rating {rating}.")
            user['rated_movies'].append({'movie_id': movie_id, 'rating': rating})

        # Print the modified users_data to verify the changes
        print("Updated users data:", users_data)

        # Save the updated data back to the file
        with open('users.json', 'w') as f:
            json.dump(users_data, f, indent=4)
        
        print("Updated ratings saved successfully.")
    else:
        print(f"User {username} not found.")


# Homepage - Display all movies
@app.route('/')
def index():
    movies = load_data(MOVIES_FILE)
    username = session.get('username')
    
    # Load the user's playlist
    playlists = load_data(PLAYLISTS_FILE)
    playlist_movies = playlists.get(username, []) if username else []
    
    return render_template('index.html', movies=movies, username=username, playlist_movies=playlist_movies, get_user_rating=get_user_rating)


# Add a new movie
@app.route('/add_movie', methods=['GET', 'POST'])
def add_movie():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        movies = load_data(MOVIES_FILE)
        new_movie = {
            "id": len(movies) + 1,
            "name": request.form['name'],
            "picture": request.form['picture'],
            "genre": request.form['genre'],
            "cast": request.form['cast'],
            "cast_picture": request.form['cast_picture'],
            "description": request.form['description'],
            "ratings": float(request.form['ratings']),
            "trailer_link": request.form['trailer_link'],
            "user_ratings": []  # Initialize empty ratings array
        }
        movies.append(new_movie)
        save_data(MOVIES_FILE, movies)
        return redirect(url_for('index'))
    return render_template('add_movie.html')

# Edit a movie
@app.route('/edit_movie/<int:movie_id>', methods=['GET', 'POST'])
def edit_movie(movie_id):
    if 'username' not in session:
        return redirect(url_for('login'))
        
    movies = load_data(MOVIES_FILE)
    movie = next((m for m in movies if m['id'] == movie_id), None)
    if request.method == 'POST':
        movie.update({
            "name": request.form['name'],
            "picture": request.form['picture'],
            "genre": request.form['genre'],
            "cast": request.form['cast'],
            "cast_picture": request.form['cast_picture'],
            "description": request.form['description'],
            "ratings": float(request.form['ratings']),
            "trailer_link": request.form['trailer_link']
        })
        save_data(MOVIES_FILE, movies)
        return redirect(url_for('index'))
    return render_template('edit_movie.html', movie=movie)

# Delete a movie
@app.route('/delete_movie/<int:movie_id>')
def delete_movie(movie_id):
    if 'username' not in session:
        return redirect(url_for('login'))
        
    movies = load_data(MOVIES_FILE)
    movies = [m for m in movies if m['id'] != movie_id]
    save_data(MOVIES_FILE, movies)
    return redirect(url_for('index'))

# User login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        users = load_data(USERS_FILE)
        user = next((u for u in users if u['username'] == username and u['password'] == password), None)
        if user:
            session['username'] = username
            return redirect(url_for('index'))
        return "Invalid credentials"
    return render_template('login.html')

# Add movie to playlist
@app.route('/add_to_playlist/<int:movie_id>', methods=['POST'])
def add_to_playlist(movie_id):
    username = session.get('username')
    if not username:
        return redirect(url_for('login'))
    
    playlists = load_data(PLAYLISTS_FILE)  # Load the current playlists from the file
    
    # Ensure playlists is a dictionary
    if not isinstance(playlists, dict):
        playlists = {}

    # Create user's playlist if it doesn't exist
    if username not in playlists:
        playlists[username] = []
    
    # Check if the movie exists in the movie list
    movies = load_data(MOVIES_FILE)
    if not any(m['id'] == movie_id for m in movies):
        return "Movie not found!"
    
    # Add movie to playlist if it's not already there
    if movie_id not in playlists[username]:
        playlists[username].append(movie_id)
        save_data(PLAYLISTS_FILE, playlists)  # Save the updated playlists to the file
    
    return redirect(url_for('index'))  # Redirect back to the homepage

# Rate a movie
@app.route('/rate_movie', methods=['POST'])
def rate_movie():
    movie_id = int(request.form.get('movie_id'))  # Get the movie ID from the form
    rating = float(request.form.get('rating'))  # Get the rating value from the form
    
    # Ensure the user is logged in
    if 'username' in session:
        username = session['username']
        
        # Update the movie's user ratings
        movies = load_data(MOVIES_FILE)
        for movie in movies:
            if movie['id'] == movie_id:
                # Ensure 'user_ratings' key exists
                if 'user_ratings' not in movie:
                    movie['user_ratings'] = []  # Initialize it if not present
                
                # Remove existing rating if user already rated this movie
                movie['user_ratings'] = [r for r in movie['user_ratings'] if r['username'] != username]
                movie['user_ratings'].append({'username': username, 'rating': rating})
                break
        
        # Save the updated movies data
        save_data(MOVIES_FILE, movies)
        
        # Update the user's rating in the users.json file
        users = load_data(USERS_FILE)
        for user in users:
            if user['username'] == username:
                # Ensure 'rated_movies' key exists
                if 'rated_movies' not in user:
                    user['rated_movies'] = []
                
                # Remove existing rating if user already rated this movie
                user['rated_movies'] = [r for r in user['rated_movies'] if r['movie_id'] != movie_id]
                user['rated_movies'].append({'movie_id': movie_id, 'rating': rating})
                break
        
        # Save the updated users data
        save_data(USERS_FILE, users)
    
    # After rating, redirect back to the previous page
    return redirect(request.referrer)  # Redirect to the previous page (where the form was submitted)


# Search movies
@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('query', '').lower()  # Convert query to lowercase for case-insensitive search
    movies = load_movies()  # Load all movies from the JSON file

    if query:
        filtered_movies = [movie for movie in movies if query in movie['name'].lower()]
    else:
        filtered_movies = movies  # Show all movies if no query is provided

    # Pass the filtered movies, get_user_rating function, and username to the template
    return render_template('index.html', movies=filtered_movies, get_user_rating=get_user_rating, username=session.get('username'))

# Get recommendations
@app.route('/recommend', methods=['GET', 'POST'])
def recommend():
    username = session.get('username')  # Get the current user's username from the session
    
    # Load your movie data (from your file, or wherever you're storing it)
    movies_data = load_movies()  # This function should return the movie data, e.g., from a JSON file
    
    # Load your user data (from your database, or where you're storing the users' ratings)
    users_data = load_users()  # This function should return the list of users with their ratings
    
    # Initialize the recommender class with the movies data and users data
    recommender = HybridRecommender(movies_data=movies_data, users_data=users_data)
    
    # Get recommended movies using the hybrid recommendation method
    recommended_movies = recommender.hybrid_recommend(username=username, n=5)
    
    # Define get_user_rating function
    def get_user_rating(movie_id, username):
        user = next((user for user in users_data if user['username'] == username), None)
        if user:
            for rating in user.get('rated_movies', []):
                if rating['movie_id'] == movie_id:
                    return rating['rating']
        return None
    
    # Render the template and pass the movies and get_user_rating function
    return render_template('index.html', movies=recommended_movies, get_user_rating=get_user_rating)

# Logout
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

# User signup
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        users = load_data(USERS_FILE)
        
        if any(u['username'] == username for u in users):
            return "Username already exists. Please choose a different username."

        users.append({
            "username": username,
            "password": password,
            "rated_movies": []
        })
        save_data(USERS_FILE, users)
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/playlist')
def playlist():
    username = session.get('username')
    if not username:
        return redirect(url_for('login'))

    playlists = load_data(PLAYLISTS_FILE)
    
    if username not in playlists:
        return "No movies in your playlist yet!"

    # Retrieve movie IDs from the user's playlist
    user_playlist = playlists.get(username, [])

    # Load all movies to display details of the movies in the user's playlist
    movies = load_data(MOVIES_FILE)

    # Filter movies based on IDs in the user's playlist
    playlist_movies = [movie for movie in movies if movie['id'] in user_playlist]

    return render_template('playlist.html', movies=playlist_movies)

@app.route('/remove_from_playlist/<int:movie_id>', methods=['POST'])
def remove_from_playlist(movie_id):
    username = session.get('username')
    if not username:
        return redirect(url_for('login'))

    playlists = load_data(PLAYLISTS_FILE)  # Load the current playlists from the file
    
    # Check if the user has a playlist and the movie exists in their playlist
    if username in playlists and movie_id in playlists[username]:
        playlists[username].remove(movie_id)  # Remove the movie from the playlist
        save_data(PLAYLISTS_FILE, playlists)  # Save the updated playlist back to the file
    
    return redirect(url_for('playlist'))  # Redirect back to the playlist page

if __name__ == '__main__':
    app.run(debug=True)
