import pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / 'model'
ASSET_DIR = BASE_DIR / 'assets'
NO_POSTER_IMAGE = ASSET_DIR / 'no_poster.svg'
TMDB_API_KEY = '8265bd1679663a7ea12ac168da84d2e8'
TMDB_POSTER_BASE_URL = 'https://image.tmdb.org/t/p/w500'


@st.cache_data
def load_model():
    movie_list_path = MODEL_DIR / 'movie_list.pkl'
    similarity_path = MODEL_DIR / 'similarity.pkl'

    if not movie_list_path.exists() or not similarity_path.exists():
        missing = [
            str(path.relative_to(BASE_DIR))
            for path in (movie_list_path, similarity_path)
            if not path.exists()
        ]
        st.error("Missing model file(s): " + ", ".join(missing))
        st.stop()

    with open(movie_list_path, 'rb') as file:
        loaded_movies = pickle.load(file)
    with open(similarity_path, 'rb') as file:
        loaded_similarity = pickle.load(file)

    if len(loaded_movies) != len(loaded_similarity):
        st.error("The movie list and similarity matrix do not match. Please regenerate the model files.")
        st.stop()

    return loaded_movies, loaded_similarity


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_poster(movie_id):
    url = f'https://api.themoviedb.org/3/movie/{movie_id}'
    params = {
        'api_key': TMDB_API_KEY,
        'language': 'en-US',
    }

    try:
        response = requests.get(url, params=params, timeout=(1, 2))
        response.raise_for_status()
        poster_path = response.json().get('poster_path')
    except requests.RequestException:
        return None

    if not poster_path:
        return None

    return f'{TMDB_POSTER_BASE_URL}{poster_path}'


def fetch_posters(movie_ids):
    with ThreadPoolExecutor(max_workers=5) as executor:
        return list(executor.map(fetch_poster, movie_ids))


def recommend(movie):
    matches = movies[movies['title'] == movie].index
    if matches.empty:
        return []

    index = matches[0]
    distances = sorted(list(enumerate(similarity[index])), reverse=True, key=lambda x: x[1])
    recommendations = []
    for i in distances[1:6]:
        movie = movies.iloc[i[0]]
        recommendations.append({
            'title': movie.title,
            'movie_id': int(movie.movie_id),
        })

    return recommendations


st.header('Movie Recommender System')
movies, similarity = load_model()

movie_list = movies['title'].values
selected_movie = st.selectbox(
    "Type or select a movie from the dropdown",
    movie_list
)

if st.button('Show Recommendation'):
    recommendations = recommend(selected_movie)
    if not recommendations:
        st.warning('No recommendations found for this movie.')
    else:
        poster_urls = fetch_posters([movie['movie_id'] for movie in recommendations])
        st.subheader('Recommended Movies')
        cols = st.columns(len(recommendations))
        for col, recommendation, poster_url in zip(cols, recommendations, poster_urls):
            with col:
                st.image(poster_url or str(NO_POSTER_IMAGE), use_container_width=True)
                st.caption(recommendation['title'])

