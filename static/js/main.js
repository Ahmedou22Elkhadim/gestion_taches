// Script principal

$(document).ready(function() {
    // Mise à jour automatique des notifications
    updateNotificationCount();
    setInterval(updateNotificationCount, 30000); // Toutes les 30 secondes
    
    // Initialisation des tooltips Bootstrap
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Auto-hide des alertes après 5 secondes
    setTimeout(function() {
        $('.alert').fadeOut('slow');
    }, 5000);
});

// Fonction pour mettre à jour le compteur de notifications
function updateNotificationCount() {
    $.ajax({
        url: '/api/notifications/count/',
        method: 'GET',
        success: function(data) {
            let badge = $('#notificationBadge');
            if (data.count > 0) {
                badge.text(data.count).show();
            } else {
                badge.hide();
            }
        }
    });
}

// Fonction pour marquer une notification comme lue
function markAsRead(notificationId) {
    $.ajax({
        url: `/notifications/${notificationId}/read/`,
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken')
        },
        success: function(response) {
            if (response.success) {
                location.reload();
            }
        }
    });
}

// Fonction pour obtenir le token CSRF
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Validation de formulaire côté client
function validateTaskForm() {
    let titre = $('#id_titre').val();
    let dateLimite = $('#id_date_limite').val();
    
    if (!titre || titre.trim().length === 0) {
        alert('Le titre de la tâche est obligatoire');
        return false;
    }
    
    if (titre.length > 200) {
        alert('Le titre ne peut pas dépasser 200 caractères');
        return false;
    }
    
    if (dateLimite) {
        let today = new Date();
        today.setHours(0, 0, 0, 0);
        let limitDate = new Date(dateLimite);
        
        if (limitDate < today) {
            alert('La date limite ne peut pas être dans le passé');
            return false;
        }
    }
    
    return true;
}

// Confirmation avant suppression
function confirmDelete(message) {
    return confirm(message || 'Êtes-vous sûr de vouloir supprimer cet élément ?');
}

// Export des données au format CSV
function exportToCSV(data, filename) {
    let csvContent = "data:text/csv;charset=utf-8,";
    
    if (data.length > 0) {
        // En-têtes
        csvContent += Object.keys(data[0]).join(",") + "\n";
        
        // Données
        data.forEach(function(row) {
            csvContent += Object.values(row).join(",") + "\n";
        });
    }
    
    let encodedUri = encodeURI(csvContent);
    let link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", filename || "export.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}