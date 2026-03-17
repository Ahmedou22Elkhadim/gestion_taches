from django import forms
from django.core.validators import MinLengthValidator, EmailValidator
from datetime import date, datetime

class LoginForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre email'
        }),
        validators=[EmailValidator()]
    )
    
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre mot de passe'
        }),
        validators=[MinLengthValidator(4)]
    )

class RegisterForm(forms.Form):
    nom = forms.CharField(
        label='Nom complet',
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Votre nom complet'
        })
    )
    
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'votre@email.com'
        }),
        validators=[EmailValidator()]
    )
    
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Minimum 4 caractères'
        }),
        validators=[MinLengthValidator(4)]
    )
    
    confirm_password = forms.CharField(
        label='Confirmer mot de passe',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirmez votre mot de passe'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Les mots de passe ne correspondent pas")
        
        return cleaned_data

class TaskForm(forms.Form):
    PRIORITE_CHOICES = [
        ('BASSE', 'Basse'),
        ('MOYENNE', 'Moyenne'),
        ('HAUTE', 'Haute'),
        ('CRITIQUE', 'Critique'),
    ]
    
    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente'),
        ('EN_COURS', 'En cours'),
        ('TERMINEE', 'Terminée'),
    ]
    
    CATEGORIE_CHOICES = [
        ('TRAVAIL', 'Travail'),
        ('PERSONNEL', 'Personnel'),
        ('ETUDES', 'Études'),
        ('SANTE', 'Santé'),
        ('FINANCES', 'Finances'),
        ('GENERAL', 'Général'),
    ]
    
    titre = forms.CharField(
        label='Titre de la tâche',
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Préparer rapport mensuel'
        })
    )
    
    description = forms.CharField(
        label='Description',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Détails de la tâche...'
        })
    )
    
    date_limite = forms.DateField(
        label='Date limite',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'min': date.today().isoformat()
        }),
        initial=date.today()
    )
    
    priorite = forms.ChoiceField(
        label='Priorité',
        choices=PRIORITE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        initial='MOYENNE'
    )
    
    categorie = forms.ChoiceField(
        label='Catégorie',
        choices=CATEGORIE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        initial='GENERAL'
    )
    
    statut = forms.ChoiceField(
        label='Statut',
        choices=STATUT_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        required=False,
        initial='EN_ATTENTE'
    )

class TaskFilterForm(forms.Form):
    STATUT_CHOICES = [
        ('', 'Tous les statuts'),
        ('EN_ATTENTE', 'En attente'),
        ('EN_COURS', 'En cours'),
        ('TERMINEE', 'Terminée'),
    ]
    
    PRIORITE_CHOICES = [
        ('', 'Toutes priorités'),
        ('BASSE', 'Basse'),
        ('MOYENNE', 'Moyenne'),
        ('HAUTE', 'Haute'),
        ('CRITIQUE', 'Critique'),
    ]
    
    CATEGORIE_CHOICES = [
        ('', 'Toutes catégories'),
        ('TRAVAIL', 'Travail'),
        ('PERSONNEL', 'Personnel'),
        ('ETUDES', 'Études'),
        ('SANTE', 'Santé'),
        ('FINANCES', 'Finances'),
        ('GENERAL', 'Général'),
    ]
    
    statut = forms.ChoiceField(
        choices=STATUT_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    priorite = forms.ChoiceField(
        choices=PRIORITE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    categorie = forms.ChoiceField(
        choices=CATEGORIE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    recherche = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Rechercher...'
        })
    )