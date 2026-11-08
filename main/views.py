from django.shortcuts import render


def index(request):
    """Главная страница (Афиша)"""
    return render(request, 'main/index.html')


def library(request):
    """Страница с играми"""
    return render(request, 'main/library.html')


def about(request):
    """Страница «О клубе»"""
    return render(request, 'main/about.html')


def rules(request):
    """Страница с правилами"""
    return render(request, 'main/rules.html')


def contacts(request):
    """Страница контактов"""
    return render(request, 'main/contacts.html')
