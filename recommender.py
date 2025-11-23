import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import csr_matrix
from sklearn.neighbors import NearestNeighbors

class HybridRecommender:
    def __init__(self, movies_data, users_data):
        self.movies_df = pd.DataFrame(movies_data)
        self.users = users_data
        self._prepare_data()

    def _prepare_data(self):
        # Prepare content-based filtering data
        self.movies_df['features'] = self.movies_df['genre'] + ' ' + self.movies_df['cast'] + ' ' + self.movies_df['description']
        self.tfidf = TfidfVectorizer(stop_words='english')
        self.tfidf_matrix = self.tfidf.fit_transform(self.movies_df['features'])
        self.content_sim = cosine_similarity(self.tfidf_matrix, self.tfidf_matrix)

        # Prepare collaborative filtering data
        self.user_ratings = self._prepare_collab_data(self.users)
        self.model_cf = self._train_collab_model()

    def _prepare_collab_data(self, users_data):
        ratings = []
        for user in users_data:
            for rating in user.get('rated_movies', []):
                ratings.append({
                    'user_id': user['username'],
                    'movie_id': rating['movie_id'],
                    'rating': rating['rating']
                })

        if not ratings:
            print("No ratings found for collaborative filtering!")
            return None

        ratings_df = pd.DataFrame(ratings)
        user_item_matrix = ratings_df.pivot(index='user_id', columns='movie_id', values='rating').fillna(0)
        return csr_matrix(user_item_matrix.values)

    def _train_collab_model(self):
        if self.user_ratings is None or self.user_ratings.shape[0] <= 1:
            print("Collaborative filtering is not feasible. Not enough data!")
            return None

        model = NearestNeighbors(metric='cosine', algorithm='brute')
        model.fit(self.user_ratings)
        print("Collaborative filtering model trained successfully!")
        return model

    def update_ratings(self, users_data):
        self.users = users_data  # Update the users list
        self._prepare_data()  # Rebuild the model with updated ratings

    def content_based_recommend(self, movie_id, n=10):
        if movie_id not in self.movies_df['id'].values:
            print(f"Movie ID {movie_id} not found in dataset.")
            return []

        idx = self.movies_df[self.movies_df['id'] == movie_id].index[0]
        sim_scores = list(enumerate(self.content_sim[idx]))
        sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
        sim_scores = sim_scores[1:n+1]  # Skip the first movie (itself)
        movie_indices = [i[0] for i in sim_scores]
        return self.movies_df.iloc[movie_indices]['id'].tolist()

    def collab_based_recommend(self, username, n=10):
        if not self.model_cf or len(self.users) <= 1:
            return []

        user_idx = next((i for i, user in enumerate(self.users) if user['username'] == username), None)
        if user_idx is None:
            return []

        distances, indices = self.model_cf.kneighbors(self.user_ratings[user_idx], n_neighbors=n+1)
        similar_users = indices.flatten()[1:]

        recommended_movies = set()
        for user_idx in similar_users:
            user_ratings = self.users[user_idx]['rated_movies']
            for rating in sorted(user_ratings, key=lambda x: x['rating'], reverse=True)[:3]:
                recommended_movies.add(rating['movie_id'])
                if len(recommended_movies) >= n:
                    break
            if len(recommended_movies) >= n:
                break

        return list(recommended_movies)[:n]

    def get_last_rated_movie(self, username):
        user_data = next((user for user in self.users if user['username'] == username), None)
        if user_data and 'rated_movies' in user_data and user_data['rated_movies']:
            # Get the most recently rated movie (last in the list)
            last_rated_movie = user_data['rated_movies'][-1]  # Fetch the latest rated movie, not highest rated
            return last_rated_movie['movie_id']
        return None

    def hybrid_recommend(self, username=None, movie_id=None, n=10):
        recommendations = set()

        if username and not movie_id:
            movie_id = self.get_last_rated_movie(username)
            if movie_id:
                print(f"Using last rated movie by {username}: Movie ID {movie_id}")
            else:
                print(f"No previous ratings found for user: {username}")
        
        if movie_id:
            content_recs = self.content_based_recommend(movie_id, n)
            recommendations.update(content_recs)

        if username and self.model_cf:
            collab_recs = self.collab_based_recommend(username, n)
            recommendations.update(collab_recs)

        if not recommendations:
            print("No recommendations found. Falling back to popular movies.")
            popular = self.movies_df.sort_values('ratings', ascending=False)['id'].tolist()[:n]
            recommendations.update(popular)

        final_recommendations = self.movies_df[self.movies_df['id'].isin(recommendations)].to_dict('records')
        print(f"Final recommendations: {[movie['id'] for movie in final_recommendations]}")
        return final_recommendations
