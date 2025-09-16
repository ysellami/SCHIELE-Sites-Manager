from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, FileResponse
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.conf import settings
import json
import os
from datetime import datetime, timedelta

from .models import Document, CategorieDocument, Tag, TypeDocument
from sites.models import Site
from tasks.models import Task
from users.decorators import role_required


@login_required
def docs_dashboard(request):
    """
    Dashboard Documents
    """
    # Statistiques générales
    stats = {
        'total_documents': Document.objects.filter(is_active=True).count(),
        'documents_publies': Document.objects.filter(
            statut=Document.StatutDocument.PUBLIE,
            is_active=True
        ).count(),
        'documents_brouillon': Document.objects.filter(
            statut=Document.StatutDocument.BROUILLON,
            is_active=True
        ).count(),
        'documents_mois': Document.objects.filter(
            date_creation__gte=timezone.now() - timedelta(days=30),
            is_active=True
        ).count(),
    }

    # Statistiques par catégorie
    categories_stats = CategorieDocument.objects.filter(is_active=True).annotate(
        nb_docs=Count('documents', filter=Q(documents__is_active=True))
    ).order_by('-nb_docs')[:5]

    # Documents récents
    documents_recents = Document.objects.select_related(
        'categorie', 'site', 'created_by'
    ).order_by('-date_creation')[:10]

    # Tags populaires
    tags_populaires = Tag.objects.annotate(
        nb_docs=Count('documents', filter=Q(documents__is_active=True))
    ).filter(nb_docs__gt=0).order_by('-nb_docs')[:10]

    # Activité récente (documents modifiés)
    activite_recente = Document.objects.filter(
        date_modification__gte=timezone.now() - timedelta(days=7)
    ).select_related(
        'categorie', 'site', 'updated_by'
    ).order_by('-date_modification')[:5]

    context = {
        'stats': stats,
        'categories_stats': categories_stats,
        'documents_recents': documents_recents,
        'tags_populaires': tags_populaires,
        'activite_recente': activite_recente,
    }

    return render(request, 'docs/dashboard.html', context)


@login_required
def document_list(request):
    """
    Liste des documents
    """
    documents = Document.objects.filter(is_active=True).select_related(
        'categorie', 'site', 'created_by'
    ).prefetch_related('tags')

    # Filtres
    categorie_id = request.GET.get('categorie', '')
    statut = request.GET.get('statut', '')
    type_doc = request.GET.get('type', '')
    site_id = request.GET.get('site', '')
    tag_id = request.GET.get('tag', '')
    search = request.GET.get('search', '')

    if categorie_id:
        documents = documents.filter(categorie_id=categorie_id)

    if statut:
        documents = documents.filter(statut=statut)

    if type_doc:
        documents = documents.filter(type_document_choice=type_doc)

    if site_id:
        documents = documents.filter(site_id=site_id)

    if tag_id:
        documents = documents.filter(tags__id=tag_id)

    if search:
        documents = documents.filter(
            Q(titre__icontains=search) |
            Q(description__icontains=search) |
            Q(nom_fichier_original__icontains=search)
        )

    # Tri
    sort_by = request.GET.get('sort', '-date_creation')
    if sort_by in ['-date_creation', 'date_creation', 'titre', '-titre', 'taille_fichier', '-taille_fichier']:
        documents = documents.order_by(sort_by)

    # Pagination
    paginator = Paginator(documents, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Données pour les filtres
    categories = CategorieDocument.objects.filter(is_active=True).order_by('nom')
    sites = Site.objects.filter(is_active=True).order_by('code_site')
    tags = Tag.objects.order_by('nom')

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'sites': sites,
        'tags': tags,
        'current_filters': {
            'categorie': categorie_id,
            'statut': statut,
            'type': type_doc,
            'site': site_id,
            'tag': tag_id,
            'search': search,
            'sort': sort_by,
        },
        'statut_choices': Document.StatutDocument.choices,
        'type_choices': Document.TypeDocumentChoices.choices,
    }

    return render(request, 'docs/document_list.html', context)


@login_required
def document_detail(request, uuid):
    """
    Détail d'un document
    """
    document = get_object_or_404(
        Document.objects.select_related(
            'categorie', 'site', 'task', 'created_by', 'updated_by'
        ).prefetch_related('tags'),
        uuid=uuid,
        is_active=True
    )

    # Vérifier les permissions
    if not document.is_public and document.created_by != request.user:
        if request.user.role not in ['manager', 'superviseur']:
            messages.error(request, _('Accès refusé à ce document.'))
            return redirect('docs:document_list')

    # Documents similaires (même catégorie)
    documents_similaires = Document.objects.filter(
        categorie=document.categorie,
        is_active=True
    ).exclude(uuid=document.uuid).order_by('-date_creation')[:5]

    context = {
        'document': document,
        'documents_similaires': documents_similaires,
        'can_edit': (
            document.created_by == request.user or
            request.user.role in ['manager', 'superviseur']
        ),
        'can_delete': (
            document.created_by == request.user or
            request.user.role == 'manager'
        ),
    }

    return render(request, 'docs/document_detail.html', context)


@login_required
@role_required(['manager', 'superviseur', 'technicien'])
def document_create(request):
    """
    Créer un nouveau document
    """
    if request.method == 'POST':
        titre = request.POST.get('titre')
        description = request.POST.get('description', '')
        categorie_id = request.POST.get('categorie')
        type_document = request.POST.get('type_document')
        site_id = request.POST.get('site')
        task_id = request.POST.get('task')
        tags_ids = request.POST.getlist('tags')
        fichier = request.FILES.get('fichier')
        is_public = request.POST.get('is_public') == 'on'

        if not all([titre, categorie_id, fichier]):
            messages.error(request, _('Tous les champs obligatoires doivent être remplis.'))
            return redirect('docs:document_create')

        try:
            categorie = CategorieDocument.objects.get(id=categorie_id, is_active=True)

            # Créer le document
            document = Document.objects.create(
                titre=titre,
                description=description,
                categorie=categorie,
                type_document_choice=type_document or Document.TypeDocumentChoices.AUTRE,
                site_id=site_id if site_id else None,
                task_id=task_id if task_id else None,
                fichier=fichier,
                is_public=is_public,
                statut=Document.StatutDocument.BROUILLON,
                created_by=request.user
            )

            # Ajouter les tags
            if tags_ids:
                document.tags.set(tags_ids)

            messages.success(request, _('Document créé avec succès.'))
            return redirect('docs:document_detail', uuid=document.uuid)

        except CategorieDocument.DoesNotExist:
            messages.error(request, _('Catégorie invalide.'))
        except Exception as e:
            messages.error(request, _('Erreur lors de la création du document: {}').format(str(e)))

    # Données pour le formulaire
    categories = CategorieDocument.objects.filter(is_active=True).order_by('nom')
    sites = Site.objects.filter(is_active=True).order_by('code_site')
    tasks = Task.objects.filter(statut__in=['en_cours', 'en_attente']).order_by('titre')
    tags = Tag.objects.order_by('nom')

    context = {
        'categories': categories,
        'sites': sites,
        'tasks': tasks,
        'tags': tags,
        'type_choices': Document.TypeDocumentChoices.choices,
    }

    return render(request, 'docs/document_create.html', context)


@login_required
@role_required(['manager', 'superviseur', 'technicien'])
def document_edit(request, uuid):
    """
    Modifier un document
    """
    document = get_object_or_404(Document, uuid=uuid, is_active=True)

    # Vérifier les permissions
    if document.created_by != request.user and request.user.role not in ['manager', 'superviseur']:
        messages.error(request, _('Accès refusé pour modifier ce document.'))
        return redirect('docs:document_detail', uuid=uuid)

    if request.method == 'POST':
        titre = request.POST.get('titre')
        description = request.POST.get('description', '')
        categorie_id = request.POST.get('categorie')
        type_document = request.POST.get('type_document')
        site_id = request.POST.get('site')
        task_id = request.POST.get('task')
        tags_ids = request.POST.getlist('tags')
        nouveau_fichier = request.FILES.get('fichier')
        is_public = request.POST.get('is_public') == 'on'
        statut = request.POST.get('statut')

        if not all([titre, categorie_id]):
            messages.error(request, _('Tous les champs obligatoires doivent être remplis.'))
            return redirect('docs:document_edit', uuid=uuid)

        try:
            categorie = CategorieDocument.objects.get(id=categorie_id, is_active=True)

            # Mettre à jour le document
            document.titre = titre
            document.description = description
            document.categorie = categorie
            document.type_document_choice = type_document or Document.TypeDocumentChoices.AUTRE
            document.site_id = site_id if site_id else None
            document.task_id = task_id if task_id else None
            document.is_public = is_public
            document.updated_by = request.user

            # Mettre à jour le statut si autorisé
            if request.user.role in ['manager', 'superviseur'] and statut:
                document.statut = statut

            # Remplacer le fichier si un nouveau est fourni
            if nouveau_fichier:
                # Supprimer l'ancien fichier
                if document.fichier:
                    try:
                        os.remove(document.fichier.path)
                    except:
                        pass

                document.fichier = nouveau_fichier
                document.version += 1

            document.save()

            # Mettre à jour les tags
            if tags_ids:
                document.tags.set(tags_ids)
            else:
                document.tags.clear()

            messages.success(request, _('Document modifié avec succès.'))
            return redirect('docs:document_detail', uuid=document.uuid)

        except CategorieDocument.DoesNotExist:
            messages.error(request, _('Catégorie invalide.'))
        except Exception as e:
            messages.error(request, _('Erreur lors de la modification du document: {}').format(str(e)))

    # Données pour le formulaire
    categories = CategorieDocument.objects.filter(is_active=True).order_by('nom')
    sites = Site.objects.filter(is_active=True).order_by('code_site')
    tasks = Task.objects.filter(statut__in=['en_cours', 'en_attente']).order_by('titre')
    tags = Tag.objects.order_by('nom')

    context = {
        'document': document,
        'categories': categories,
        'sites': sites,
        'tasks': tasks,
        'tags': tags,
        'type_choices': Document.TypeDocumentChoices.choices,
        'statut_choices': Document.StatutDocument.choices,
        'can_change_status': request.user.role in ['manager', 'superviseur'],
    }

    return render(request, 'docs/document_edit.html', context)


@login_required
@role_required(['manager', 'superviseur'])
def document_delete(request, uuid):
    """
    Supprimer un document
    """
    document = get_object_or_404(Document, uuid=uuid, is_active=True)

    # Vérifier les permissions
    if document.created_by != request.user and request.user.role != 'manager':
        messages.error(request, _('Accès refusé pour supprimer ce document.'))
        return redirect('docs:document_detail', uuid=uuid)

    if request.method == 'POST':
        try:
            # Marquer comme supprimé au lieu de supprimer physiquement
            document.statut = Document.StatutDocument.SUPPRIME
            document.is_active = False
            document.updated_by = request.user
            document.save()

            messages.success(request, _('Document supprimé avec succès.'))
            return redirect('docs:document_list')

        except Exception as e:
            messages.error(request, _('Erreur lors de la suppression du document: {}').format(str(e)))

    context = {
        'document': document,
    }

    return render(request, 'docs/document_delete.html', context)


@login_required
def document_download(request, uuid):
    """
    Télécharger un document
    """
    document = get_object_or_404(Document, uuid=uuid, is_active=True)

    # Vérifier les permissions
    if not document.is_public and document.created_by != request.user:
        if request.user.role not in ['manager', 'superviseur']:
            messages.error(request, _('Accès refusé à ce document.'))
            return redirect('docs:document_list')

    if not document.fichier:
        messages.error(request, _('Aucun fichier associé à ce document.'))
        return redirect('docs:document_detail', uuid=uuid)

    try:
        # Retourner le fichier
        response = FileResponse(
            document.fichier.open('rb'),
            as_attachment=True,
            filename=document.nom_fichier_original or document.nom_fichier
        )

        return response

    except Exception as e:
        messages.error(request, _('Erreur lors du téléchargement: {}').format(str(e)))
        return redirect('docs:document_detail', uuid=uuid)


@login_required
def document_preview(request, uuid):
    """
    Prévisualiser un document (pour les images et PDFs)
    """
    document = get_object_or_404(Document, uuid=uuid, is_active=True)

    # Vérifier les permissions
    if not document.is_public and document.created_by != request.user:
        if request.user.role not in ['manager', 'superviseur']:
            return JsonResponse({'error': 'Accès refusé'}, status=403)

    if not document.can_preview:
        return JsonResponse({'error': 'Prévisualisation non disponible pour ce type de fichier'}, status=400)

    try:
        # Pour les images, retourner l'URL directe
        if document.is_image:
            return JsonResponse({
                'type': 'image',
                'url': document.fichier.url,
                'title': document.titre
            })

        # Pour les PDFs, retourner l'URL pour l'embed
        elif document.is_pdf:
            return JsonResponse({
                'type': 'pdf',
                'url': document.fichier.url,
                'title': document.titre
            })

        else:
            return JsonResponse({'error': 'Type de fichier non supporté'}, status=400)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def category_list(request):
    """
    Liste des catégories de documents
    """
    categories = CategorieDocument.objects.filter(is_active=True).annotate(
        nb_docs=Count('documents', filter=Q(documents__is_active=True))
    ).order_by('ordre', 'nom')

    context = {
        'categories': categories,
    }

    return render(request, 'docs/category_list.html', context)


@login_required
def category_detail(request, pk):
    """
    Détail d'une catégorie avec ses documents
    """
    categorie = get_object_or_404(CategorieDocument, pk=pk, is_active=True)

    documents = Document.objects.filter(
        categorie=categorie,
        is_active=True
    ).select_related('site', 'created_by').prefetch_related('tags')

    # Filtres
    statut = request.GET.get('statut', '')
    if statut:
        documents = documents.filter(statut=statut)

    # Pagination
    paginator = Paginator(documents, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'categorie': categorie,
        'page_obj': page_obj,
        'current_filters': {
            'statut': statut,
        },
        'statut_choices': Document.StatutDocument.choices,
    }

    return render(request, 'docs/category_detail.html', context)
