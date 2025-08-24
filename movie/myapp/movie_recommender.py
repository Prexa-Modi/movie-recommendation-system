import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# Load MovieLens Dataset
def load_data():
    movies_url = "http://files.grouplens.org/datasets/movielens/ml-100k/u.item"
    movies_columns = ["movie_id", "title", "release_date", "video_release_date", "IMDb_URL", "unknown",
                      "Action", "Adventure", "Animation", "Children's", "Comedy", "Crime", "Documentary",
                      "Drama", "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery", "Romance", "Sci-Fi",
                      "Thriller", "War", "Western"]

    movies = pd.read_csv(
        movies_url, sep="|", header=None, encoding="latin-1", names=movies_columns, usecols=range(24)
    )

    # Combine genres into a single string
    genre_columns = movies_columns[6:]
    movies["genres"] = movies[genre_columns].apply(lambda row: " ".join([col for col, val in row.items() if val == 1]),
                                                   axis=1)
    movies["content"] = movies["title"] + " " + movies["genres"]
    movies = movies[["movie_id", "title", "content"]]
    return movies


# Initialize Dataset
movies = load_data()

# Compute TF-IDF and Cosine Similarity
tfidf = TfidfVectorizer(stop_words="english")
tfidf_matrix = tfidf.fit_transform(movies["content"])
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)


# Recommendation Function
def get_recommendations(title):
    try:
        # Find the index of the movie in the dataset
        idx = movies[movies["title"].str.contains(title, case=False, na=False)].index[0]
    except IndexError:
        return f"Movie '{title}' not found in the dataset."

    # Compute similarity scores
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)

    # Get the indices of the top 10 most similar movies
    top_indices = [i[0] for i in sim_scores[1:11]]

    # Return recommendations as a list of dictionaries
    recommendations = movies.iloc[top_indices][["title"]].to_dict(orient="records")
    return recommendations
