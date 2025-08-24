import requests
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import urllib.parse


OMDB_API_KEY = "e74965f5"  # Replace with your OMDb API key
OMDB_BASE_URL = "http://www.omdbapi.com/"

# Load datasets
movies = pd.read_csv('myapp/movies.csv')
ratings = pd.read_csv('myapp/ratings.csv')

user_item_matrix = ratings.pivot_table(index='userId', columns='movieId', values='rating').fillna(0)
from sklearn.metrics.pairwise import cosine_similarity
item_similarity_df = pd.DataFrame(cosine_similarity(user_item_matrix.T),
                                  index=user_item_matrix.columns,
                                  columns=user_item_matrix.columns)
# Remove release years from movie titles
movies['title'] = movies['title'].str.replace(r'\(\d{4}\)', '', regex=True).str.strip()

# Prepare content-based filtering
movies['content'] = movies['genres'].str.replace('|', ' ') + ' ' + movies['title']
tfidf = TfidfVectorizer(stop_words='english')
tfidf_matrix = tfidf.fit_transform(movies['content'])
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
indices = pd.Series(movies.index, index=movies['title']).drop_duplicates()


def fetch_movie_poster(title):
    """Fetches movie poster from OMDb API."""
    params = {"apikey": OMDB_API_KEY, "t": title}
    response = requests.get(OMDB_BASE_URL, params=params)
    if response.status_code == 200:
        data = response.json()
        return data.get("Poster", "https://via.placeholder.com/200x300?text=No+Poster")
    return "https://via.placeholder.com/200x300?text=No+Poster"


def fetch_movie_details(title):
    """Fetches detailed movie information from OMDb API."""
    encoded_title = urllib.parse.quote(title)  # ✅ Encode spaces properly
    params = {"apikey": OMDB_API_KEY, "t": encoded_title}
    response = requests.get(OMDB_BASE_URL, params=params)

    if response.status_code == 200:
        data = response.json()
        if data.get("Response") == "True":  # ✅ Ensure the movie was found
            return data  # ✅ Return valid movie data

    return None  # ✅ Return None if API request fails or movie not found



def get_recommendations(title, method='content', top_n=10):
    title = title.strip().lower()
    matches = [movie for movie in indices.index if title in movie.lower()]
    if not matches:
        return [{
            "title": "Movie not found",
            "poster": "https://via.placeholder.com/200x300?text=No+Poster",
            "movie_id": 0
        }]

    idx = indices[matches[0]]

    if method == 'content':
        sim_scores = sorted(list(enumerate(cosine_sim[idx])), key=lambda x: x[1], reverse=True)[1:top_n + 1]
        movie_indices = [i[0] for i in sim_scores]
        recommendations = movies.iloc[movie_indices]

    elif method == 'feature':
        features = tfidf_matrix.toarray()
        kmeans = KMeans(n_clusters=10, random_state=42)
        cluster_labels = kmeans.fit_predict(features)
        target_cluster = cluster_labels[idx]
        cluster_movies = [i for i, label in enumerate(cluster_labels) if label == target_cluster]
        sim_scores = sorted([(i, cosine_sim[idx][i]) for i in cluster_movies], key=lambda x: x[1], reverse=True)[:top_n]
        movie_indices = [i[0] for i in sim_scores]
        recommendations = movies.iloc[movie_indices]

    elif method == 'hybrid':
        sim_scores_content = sorted(list(enumerate(cosine_sim[idx])), key=lambda x: x[1], reverse=True)
        features = tfidf_matrix.toarray()
        kmeans = KMeans(n_clusters=10, random_state=42)
        cluster_labels = kmeans.fit_predict(features)
        target_cluster = cluster_labels[idx]
        cluster_movies = [i for i, label in enumerate(cluster_labels) if label == target_cluster]
        sim_scores_feature = [(i, cosine_sim[idx][i]) for i in cluster_movies]

        hybrid_scores = {}
        for i, score in sim_scores_content[:top_n]:
            hybrid_scores[i] = hybrid_scores.get(i, 0) + 0.7 * score
        for i, score in sim_scores_feature[:top_n]:
            hybrid_scores[i] = hybrid_scores.get(i, 0) + 0.3 * score

        hybrid_scores = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)
        movie_indices = [i[0] for i in hybrid_scores[:top_n]]
        recommendations = movies.iloc[movie_indices]

    else:
        return [{
            "title": "Invalid method selected",
            "poster": "https://via.placeholder.com/200x300?text=Error",
            "movie_id": 0
        }]

    return [
        {
            "title": row["title"],
            "poster": fetch_movie_poster(row["title"]),
            "movie_id": row["movieId"]
        }
        for _, row in recommendations.iterrows()
    ]


def get_collaborative_recommendations(movie_title, top_n=10):
    # Get movie ID from title
    try:
        movie_id = movies[movies['title'].str.contains(movie_title, case=False, na=False)]['movieId'].values[0]
    except IndexError:
        return []

    # Get similar movies using item-based collaborative filtering
    similar_scores = item_similarity_df[movie_id].sort_values(ascending=False)[1:top_n+1]
    recommended_ids = similar_scores.index.tolist()

    # Fetch titles
    recommended_movies = movies[movies['movieId'].isin(recommended_ids)]
    return recommended_movies[['title']].to_dict(orient='records')

