from django.urls import path
from . import views

urlpatterns = [
    # Authentification
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Tâches
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/create/', views.task_create, name='task_create'),
    path('tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('tasks/<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('tasks/<int:task_id>/complete/', views.task_complete, name='task_complete'),
    
    # Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/count/', views.get_notification_count, name='notification_count'),
    
    # Statistiques
    path('statistiques/', views.statistiques, name='statistiques'),
    
    # Exports
    path('export/tasks/pdf/', views.export_tasks_pdf, name='export_tasks_pdf'),
    path('export/stats/pdf/', views.export_stats_pdf, name='export_stats_pdf'),
    path('export/tasks/excel/', views.export_tasks_excel, name='export_tasks_excel'),
]