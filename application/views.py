from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from datetime import datetime
import json
import csv
import io
import oracledb
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from .forms import LoginForm, RegisterForm, TaskForm, TaskFilterForm
from .models import UtilisateurManager, TaskManager, NotificationManager, StatistiquesManager


import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

# ============================================
# AUTHENTIFICATION
# ============================================

def login_view(request):
    """Page de connexion"""
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            
            user = UtilisateurManager.authenticate(email, password)
            
            if user:
                request.session['user_id'] = user['id']
                request.session['user_nom'] = user['nom']
                request.session['user_email'] = user['email']
                request.session['user_role'] = user['role']
                
                messages.success(request, f'Bienvenue {user["nom"]}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Email ou mot de passe incorrect')
    else:
        form = LoginForm()
    
    return render(request, 'login.html', {'form': form})

def register_view(request):
    """Page d'inscription"""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                user_id = UtilisateurManager.create_user(
                    nom=form.cleaned_data['nom'],
                    email=form.cleaned_data['email'],
                    password=form.cleaned_data['password']
                )
                messages.success(request, 'Compte créé avec succès! Vous pouvez maintenant vous connecter.')
                return redirect('login')
            except Exception as e:
                messages.error(request, str(e))
    else:
        form = RegisterForm()
    
    return render(request, 'register.html', {'form': form})

def logout_view(request):
    """Déconnexion"""
    request.session.flush()
    messages.info(request, 'Vous avez été déconnecté')
    return redirect('login')

# ============================================
# DASHBOARD & ACCUEIL
# ============================================

def index(request):
    """Page d'accueil"""
    if request.session.get('user_id'):
        return redirect('dashboard')
    return render(request, 'index.html')

# Dans application/views.py - fonction dashboard
def dashboard(request):
    """Tableau de bord principal"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    try:
        # Testons chaque appel un par un
        print("1. Récupération des tâches...")
        tasks = TaskManager.get_user_tasks(user_id)
        print(f"✅ Tâches récupérées: {len(tasks)}")
        
        print("2. Récupération des notifications...")
        notifications = NotificationManager.get_user_notifications(user_id, non_lues_seulement=True)
        print(f"✅ Notifications récupérées: {len(notifications)}")
        
        print("3. Récupération des stats...")
        stats = StatistiquesManager.get_user_stats(user_id)
        print(f"✅ Stats récupérées: {stats}")
        
        print("4. Récupération des catégories...")
        categories = StatistiquesManager.get_category_distribution(user_id)
        print(f"✅ Catégories récupérées: {len(categories)}")
        
        notification_count = NotificationManager.get_notification_count(user_id)
        
        # Statistiques rapides
        stats_rapides = {
            'total': len(tasks),
            'terminees': sum(1 for t in tasks if t['STATUT'] == 'TERMINEE'),
            'en_cours': sum(1 for t in tasks if t['STATUT'] == 'EN_COURS'),
            'en_attente': sum(1 for t in tasks if t['STATUT'] == 'EN_ATTENTE'),
            'en_retard': sum(1 for t in tasks if t.get('ETAT') == 'En retard'),
            'priorite_haute': sum(1 for t in tasks if t['PRIORITE'] in ['HAUTE', 'CRITIQUE']),
        }
        
        tasks_recentes = sorted(tasks, key=lambda x: x['DATE_LIMITE'], reverse=False)[:5]
        
        context = {
            'tasks': tasks_recentes,
            'notifications': notifications[:5],
            'stats': stats,
            'stats_rapides': stats_rapides,
            'categories': categories,
            'notification_count': notification_count,
            'user_nom': request.session.get('user_nom'),
        }
        
        return render(request, 'dashboard.html', context)
        
    except Exception as e:
        print(f"❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        raise

# ============================================
# GESTION DES TÂCHES
# ============================================

from django.db import connection
from django.core.paginator import Paginator

def task_list(request):
    """Liste des tâches avec filtres"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    # Récupérer les paramètres de filtre
    statut = request.GET.get('statut')
    priorite = request.GET.get('priorite')
    categorie = request.GET.get('categorie')
    
    # Utiliser TaskManager au lieu de l'ORM Django
    tasks = TaskManager.get_user_tasks(user_id, statut, priorite, categorie)
    
    # Pagination manuelle (optionnel)
    from django.core.paginator import Paginator
    paginator = Paginator(tasks, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Créer le formulaire de filtre
    from .forms import TaskFilterForm
    filter_form = TaskFilterForm(request.GET or None)
    
    context = {
        'page_obj': page_obj,
        'filter_form': filter_form,
        'total_tasks': len(tasks),
    }
    
    return render(request, 'task_list.html', context)


def task_create(request):
    """Création d'une nouvelle tâche"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            try:
                task_id = TaskManager.create_task(
                    user_id=user_id,
                    titre=form.cleaned_data['titre'],
                    description=form.cleaned_data['description'],
                    date_limite=form.cleaned_data['date_limite'],
                    priorite=form.cleaned_data['priorite'],
                    categorie=form.cleaned_data['categorie']
                )
                messages.success(request, 'Tâche créée avec succès!')
                return redirect('task_detail', task_id=task_id)
            except Exception as e:
                messages.error(request, f'Erreur: {e}')
    else:
        form = TaskForm()
    
    return render(request, 'task_form.html', {'form': form, 'action': 'Créer'})

def task_detail(request, task_id):
    """Détail d'une tâche"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    task = TaskManager.get_task_detail(task_id, user_id)
    
    if not task:
        messages.error(request, 'Tâche non trouvée')
        return redirect('task_list')
    
    return render(request, 'task_detail.html', {'task': task})

def task_edit(request, task_id):
    """Modification d'une tâche"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    task = TaskManager.get_task_detail(task_id, user_id)
    
    if not task:
        messages.error(request, 'Tâche non trouvée')
        return redirect('task_list')
    
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            try:
                TaskManager.update_task(
                    task_id=task_id,
                    user_id=user_id,
                    titre=form.cleaned_data['titre'],
                    description=form.cleaned_data['description'],
                    date_limite=form.cleaned_data['date_limite'],
                    priorite=form.cleaned_data['priorite'],
                    categorie=form.cleaned_data['categorie'],
                    statut=form.cleaned_data['statut']
                )
                messages.success(request, 'Tâche modifiée avec succès!')
                return redirect('task_detail', task_id=task_id)
            except Exception as e:
                messages.error(request, f'Erreur: {e}')
    else:
        initial_data = {
            'titre': task['TITRE'],
            'description': task['DESCRIPTION'],
            'date_limite': datetime.strptime(task['DATE_LIMITE'], '%d/%m/%Y').date(),
            'priorite': task['PRIORITE'],
            'categorie': task['CATEGORIE'],
            'statut': task['STATUT'],
        }
        form = TaskForm(initial=initial_data)
    
    return render(request, 'task_form.html', {
        'form': form, 
        'action': 'Modifier',
        'task_id': task_id
    })

def task_delete(request, task_id):
    """Suppression d'une tâche"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Non authentifié'})
    
    if request.method == 'POST':
        try:
            TaskManager.delete_task(task_id, user_id)
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

def task_complete(request, task_id):
    """Marquer une tâche comme terminée"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Non authentifié'})
    
    if request.method == 'POST':
        try:
            TaskManager.complete_task(task_id, user_id)
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

# ============================================
# NOTIFICATIONS
# ============================================

def notifications(request):
    """Page des notifications"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    notifications = NotificationManager.get_user_notifications(user_id, non_lues_seulement=False)
    
    # Débogage - Afficher la première notification pour voir sa structure
    if notifications:
        print("Structure d'une notification:", notifications[0].keys())
        print("Contenu:", notifications[0])
    
    # Pagination
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_non_lues': sum(1 for n in notifications if n.get('VUE') == 'N')
    }
    
    return render(request, 'notifications.html', context)

def mark_notification_read(request, notification_id):
    """Marquer une notification comme lue"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Non authentifié'})
    
    if request.method == 'POST':
        try:
            NotificationManager.mark_as_read(notification_id, user_id)
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

def get_notification_count(request):
    """API: Récupérer le nombre de notifications non lues"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'count': 0})
    
    count = NotificationManager.get_notification_count(user_id)
    return JsonResponse({'count': count})

# ============================================
# STATISTIQUES
# ============================================

def statistiques(request):
    """Page des statistiques"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    # Statistiques utilisateur
    stats = StatistiquesManager.get_user_stats(user_id)
    
    # Distribution par catégorie
    categories = StatistiquesManager.get_category_distribution(user_id)
    
    # Statistiques globales (admin seulement)
    global_stats = None
    if request.session.get('user_role') == 'ADMIN':
        global_stats = StatistiquesManager.get_global_stats()
    
    context = {
        'stats': stats,
        'categories': categories,
        'global_stats': global_stats,
        'is_admin': request.session.get('user_role') == 'ADMIN'
    }
    
    return render(request, 'statistiques.html', context)

# ============================================
# EXPORTS PDF & EXCEL
# ============================================

def export_tasks_pdf(request):
    """Export des tâches en PDF"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    # Récupération des tâches
    tasks = TaskManager.get_user_tasks(user_id)
    
    # Création du PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = styles['Heading1']
    
    # Titre
    title = Paragraph(f"Liste des tâches - {request.session.get('user_nom')}", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.25 * inch))
    
    # Date d'édition
    date_style = ParagraphStyle(
        'DateStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.gray
    )
    date_text = Paragraph(f"Édité le {datetime.now().strftime('%d/%m/%Y à %H:%M')}", date_style)
    elements.append(date_text)
    elements.append(Spacer(1, 0.25 * inch))
    
    # Données du tableau
    data = [['Titre', 'Date limite', 'Priorité', 'Statut', 'Catégorie']]
    
    for task in tasks:
        data.append([
            task['TITRE'][:50],
            task['DATE_LIMITE'],
            task['PRIORITE'],
            task['STATUT'].replace('_', ' '),
            task['CATEGORIE']
        ])
    
    # Création du tableau
    table = Table(data, colWidths=[2.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
    ]))
    
    elements.append(table)
    
    # Statistiques rapides
    elements.append(Spacer(1, 0.3 * inch))
    stats_style = ParagraphStyle(
        'StatsStyle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.blue
    )
    
    total_tasks = len(tasks)
    completed = sum(1 for t in tasks if t['STATUT'] == 'TERMINEE')
    in_progress = sum(1 for t in tasks if t['STATUT'] == 'EN_COURS')
    pending = sum(1 for t in tasks if t['STATUT'] == 'EN_ATTENTE')
    
    stats_text = Paragraph(
        f"Récapitulatif: {total_tasks} tâches au total | "
        f"{completed} terminées | {in_progress} en cours | {pending} en attente",
        stats_style
    )
    elements.append(stats_text)
    
    doc.build(elements)
    
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="taches_{datetime.now().strftime("%Y%m%d")}.pdf"'
    
    return response

def export_stats_pdf(request):
    """Export des statistiques en PDF"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    # Récupération des stats
    stats = StatistiquesManager.get_user_stats(user_id)
    categories = StatistiquesManager.get_category_distribution(user_id)
    
    # Création du PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    styles = getSampleStyleSheet()
    
    # Titre
    title = Paragraph(f"Statistiques - {request.session.get('user_nom')}", styles['Heading1'])
    elements.append(title)
    elements.append(Spacer(1, 0.25 * inch))
    
    # Date
    date_text = Paragraph(f"Édité le {datetime.now().strftime('%d/%m/%Y')}", styles['Normal'])
    elements.append(date_text)
    elements.append(Spacer(1, 0.25 * inch))
    
    # Statistiques générales
    stats_title = Paragraph("Résumé général", styles['Heading2'])
    elements.append(stats_title)
    elements.append(Spacer(1, 0.1 * inch))
    
    stats_data = [
        ['Indicateur', 'Valeur'],
        ['Total des tâches', stats['TOTAL'] if stats else '0'],
        ['Tâches terminées', stats['TERMINEES'] if stats else '0'],
        ['Tâches en cours', stats['EN_COURS'] if stats else '0'],
        ['Tâches en attente', stats['EN_ATTENTE'] if stats else '0'],
        ['Priorité haute/critique', stats['PRIORITE_HAUTE'] if stats else '0'],
        ['Tâches en retard', stats['EN_RETARD'] if stats else '0'],
        ['Taux de complétion', f"{stats['TAUX_COMPLETION'] if stats else 0}%"],
    ]
    
    stats_table = Table(stats_data, colWidths=[2.5*inch, 1.5*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ]))
    
    elements.append(stats_table)
    elements.append(Spacer(1, 0.3 * inch))
    
    # Distribution par catégorie
    if categories:
        cat_title = Paragraph("Distribution par catégorie", styles['Heading2'])
        elements.append(cat_title)
        elements.append(Spacer(1, 0.1 * inch))
        
        cat_data = [['Catégorie', 'Nombre de tâches']]
        for cat in categories:
            cat_data.append([cat['categorie'], str(cat['nombre'])])
        
        cat_table = Table(cat_data, colWidths=[2.5*inch, 1.5*inch])
        cat_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        elements.append(cat_table)
    
    doc.build(elements)
    
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="statistiques_{datetime.now().strftime("%Y%m%d")}.pdf"'
    
    return response

def export_tasks_excel(request):
    """Export des tâches en Excel"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    tasks = TaskManager.get_user_tasks(user_id)
    
    # Création du workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tâches"
    
    # En-têtes
    headers = ['Titre', 'Description', 'Date création', 'Date limite', 
               'Priorité', 'Statut', 'Catégorie', 'État']
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal='center')
    
    # Données
    for row, task in enumerate(tasks, 2):
        ws.cell(row=row, column=1, value=task['TITRE'])
        ws.cell(row=row, column=2, value=task['DESCRIPTION'][:100] if task['DESCRIPTION'] else '')
        ws.cell(row=row, column=3, value=task['DATE_CREATION'])
        ws.cell(row=row, column=4, value=task['DATE_LIMITE'])
        ws.cell(row=row, column=5, value=task['PRIORITE'])
        ws.cell(row=row, column=6, value=task['STATUT'])
        ws.cell(row=row, column=7, value=task['CATEGORIE'])
        ws.cell(row=row, column=8, value=task['ETAT'])
    
    # Ajustement largeur colonnes
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Création feuille statistiques
    ws_stats = wb.create_sheet("Statistiques")
    
    stats = StatistiquesManager.get_user_stats(user_id)
    
    if stats:
        stats_headers = ['Indicateur', 'Valeur']
        for col, header in enumerate(stats_headers, 1):
            cell = ws_stats.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
        
        stats_data = [
            ('Total tâches', stats['TOTAL']),
            ('Tâches terminées', stats['TERMINEES']),
            ('En cours', stats['EN_COURS']),
            ('En attente', stats['EN_ATTENTE']),
            ('Priorité haute', stats['PRIORITE_HAUTE']),
            ('En retard', stats['EN_RETARD']),
            ('Taux complétion', f"{stats['TAUX_COMPLETION']}%"),
        ]
        
        for row, (key, value) in enumerate(stats_data, 2):
            ws_stats.cell(row=row, column=1, value=key)
            ws_stats.cell(row=row, column=2, value=value)
    
    # Sauvegarde
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="taches_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    
    wb.save(response)
    return response