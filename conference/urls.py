from django.urls import path
from . import views
from .views import CustomLoginView, download_all_papers, admin_dashboard

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('register/', views.register, name='register'),
    path('logout/', views.user_logout, name='logout'),
    path('submit/', views.submit_paper, name='submit_paper'),
    path('my-papers/', views.my_papers, name='my_papers'),
    path('review/', views.review_papers, name='review_papers'),
    path('submit-review/<int:paper_id>/', views.submit_review, name='submit_review'),
    path('accept/<int:paper_id>/', views.accept_paper, name='accept_paper'),
    path('reject/<int:paper_id>/', views.reject_paper, name='reject_paper'),
    path('review-action/<int:paper_id>/', views.review_action, name='review_action'),
    path('download_all/', download_all_papers, name='download_all_papers'),
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('receipt/<int:paper_id>/', views.paper_receipt, name='paper_receipt'),

]
