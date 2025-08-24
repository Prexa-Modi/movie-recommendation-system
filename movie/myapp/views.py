from django.shortcuts import render
import requests
import pandas as pd
from .utils import get_recommendations, fetch_movie_details , get_collaborative_recommendations

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required



OMDB_API_KEY = "e74965f5"  # Replace with your OMDb API key
OMDB_BASE_URL = "http://www.omdbapi.com/"

ratings = pd.read_csv('myapp/ratings.csv')
def index(request):
    return render(request, 'index.html')
'''
def recommend(request):
    recommendations = []
    if request.method == 'POST':
        title = request.POST.get('movie_title')
        method = request.POST.get('recommendation_method')

        if title and method:
            recommended_movies = get_recommendations(title, method=method)

            recommendations = []
            for movie in recommended_movies:
                title = movie.get('title') or 'Unknown'
                poster = movie.get('poster')
                recommendations.append({'title': title, 'poster': poster})

    return render(request, 'index.html', {'recommendations': recommendations})
'''


def recommend(request):
    recommendations = []
    if request.method == 'POST':
        title = request.POST.get('movie_title')
        method = request.POST.get('recommendation_method')  # 'content' or 'collaborative'

        if title and method:
            if method == 'collaborative':
                recommended_movies = get_collaborative_recommendations(title)
            else:
                recommended_movies = get_recommendations(title)

            for movie in recommended_movies:
                movie_title = movie.get('title') or 'Unknown'

                # Optional: try to fetch poster using OMDb (based on title)
                poster = None
                try:
                    response = requests.get(f"http://www.omdbapi.com/?apikey={OMDB_API_KEY}&t={movie_title}")
                    data = response.json()
                    poster = data.get("Poster")
                except:
                    pass

                recommendations.append({
                    'title': movie_title,
                    'poster': poster
                })

    return render(request, 'index.html', {
        'recommendations': recommendations,
        'selected_method': method,
        'movie_name': title,
    })

'''
def recommend(request):
    recommendations = []
    if request.method == 'POST':
        title = request.POST.get('movie_title')
        method = request.POST.get('recommendation_method')  # 'content', 'collaborative', or 'surprise'
        mood = request.POST.get('mood')  # New mood selection field

        if method == 'surprise':
            recommended_movies = get_surprise_movie()
        elif method == 'mood' and mood:
            recommended_movies = get_recommendations(title, method='content', mood=mood)
        else:
            recommended_movies = get_recommendations(title, method=method)

        for movie in recommended_movies:
            movie_title = movie.get('title') or 'Unknown'
            poster = movie.get('poster')

            recommendations.append({
                'title': movie_title,
                'poster': poster
            })

    return render(request, 'index.html', {
        'recommendations': recommendations,
        'selected_method': method,
        'movie_name': title,
        'selected_mood': mood
    })
'''

def fetch_movie_details(title):
    url = f"http://www.omdbapi.com/?t={title}&apikey={OMDB_API_KEY}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        if data.get('Response') == 'True':
            return data
    return None

def movie_details(request, title):
    movie = fetch_movie_details(title)
    if not movie:
        return render(request, 'index.html', {'error': "Movie not found."})
    return render(request, 'movie_detail.html', {'movie': movie})

def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists!")
        else:
            User.objects.create_user(username=username, password=password)
            messages.success(request, "Registration successful!")
            return redirect('login')
    return render(request, 'registration/register.html')

def login_view(request):
    if request.method == 'POST':
        user = authenticate(request, username=request.POST['username'], password=request.POST['password'])
        if user is not None:
            login(request, user)
            return redirect('index')
        else:
            messages.error(request, "Invalid credentials")
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')