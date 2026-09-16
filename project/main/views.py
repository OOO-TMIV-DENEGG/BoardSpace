from django.shortcuts import render

def index(request):
    return render(request, 'main/main.html')
# Create your views here.

# пример с ии не работает
# def product_list(request):
#     products = Product.objects.all().order_by('-price')
#    
#     # Передаём данные в шаблон через словарь (контекст)
#     context = {
#         'products': products,
#         'title': 'Каталог товаров',
#         'count': products.count(),
#     }
#     return render(request, 'main/product_list.html', context)