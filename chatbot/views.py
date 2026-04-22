import os
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .chatbot_engine import get_bot_response
from .document_processor import extract_text_from_file
from .models import ChatLog, WelcomeMessage, KnowledgeDocument


def index(request):
    welcome = WelcomeMessage.objects.first()
    welcome_text = welcome.message if welcome else "Welcome to TTSET GLOBAL LTD. How can I help you today?"
    docs = KnowledgeDocument.objects.filter(is_active=True).values('id', 'title', 'file_type', 'uploaded_at')
    return render(request, 'chatbot/index.html', {
        'welcome_text': welcome_text,
        'documents': list(docs),
    })


def chat_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=400)
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        if not user_message:
            return JsonResponse({'error': 'Empty message'}, status=400)

        bot_response, source = get_bot_response(user_message)
        ChatLog.objects.create(
            user_message=user_message,
            bot_response=bot_response,
            source=source
        )
        return JsonResponse({'response': bot_response, 'source': source})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def upload_document(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)
    try:
        uploaded_file = request.FILES.get('document')
        if not uploaded_file:
            return JsonResponse({'error': 'No file provided'}, status=400)

        ext = os.path.splitext(uploaded_file.name)[1].lower().lstrip('.')
        if ext not in ('pdf', 'docx', 'txt'):
            return JsonResponse({'error': 'Only PDF, DOCX, and TXT files are supported.'}, status=400)

        title = request.POST.get('title', '').strip() or uploaded_file.name
        extracted = extract_text_from_file(uploaded_file, ext)

        doc = KnowledgeDocument.objects.create(
            title=title,
            file=uploaded_file,
            file_type=ext,
            extracted_text=extracted,
        )
        return JsonResponse({
            'success': True,
            'id': doc.id,
            'title': doc.title,
            'file_type': doc.file_type,
            'chars': len(extracted),
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def delete_document(request, doc_id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'DELETE required'}, status=400)
    try:
        doc = KnowledgeDocument.objects.get(id=doc_id)
        doc.delete()
        return JsonResponse({'success': True})
    except KnowledgeDocument.DoesNotExist:
        return JsonResponse({'error': 'Document not found'}, status=404)


def list_documents(request):
    docs = KnowledgeDocument.objects.filter(is_active=True).values(
        'id', 'title', 'file_type', 'uploaded_at'
    )
    return JsonResponse({'documents': list(docs)})
