from django.db import models
import os


class ChatRule(models.Model):
    keyword = models.CharField(max_length=200, unique=True)
    response = models.TextField()
    category = models.CharField(max_length=100, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.keyword

    class Meta:
        ordering = ['keyword']


class ChatLog(models.Model):
    SOURCE_CHOICES = [
        ('rule',       'Rule'),
        ('document',   'Knowledge Document'),
        ('scraped_db', 'Scraped Cache'),
        ('web',        'Web / Wikipedia'),
        ('fallback',   'Fallback'),
    ]
    user_message = models.TextField()
    bot_response = models.TextField()
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='rule')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.source}] {self.created_at:%Y-%m-%d %H:%M} — {self.user_message[:40]}"

    class Meta:
        ordering = ['-created_at']


class WelcomeMessage(models.Model):
    message = models.TextField()

    def __str__(self):
        return "Welcome Message"


class FallbackResponse(models.Model):
    message = models.TextField()

    def __str__(self):
        return "Fallback Response"


class ScrapedKnowledge(models.Model):
    query = models.CharField(max_length=300, unique=True)
    answer = models.TextField()
    source_url = models.URLField(max_length=500, blank=True)
    scraped_at = models.DateTimeField(auto_now_add=True)
    hit_count = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.query[:60]} (hits: {self.hit_count})"

    class Meta:
        ordering = ['-hit_count', '-scraped_at']
        verbose_name = 'Scraped Knowledge'
        verbose_name_plural = 'Scraped Knowledge'


def document_upload_path(instance, filename):
    return os.path.join('knowledge_docs', filename)


class KnowledgeDocument(models.Model):
    FILE_TYPE_CHOICES = [('pdf', 'PDF'), ('docx', 'DOCX'), ('txt', 'TXT')]
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to=document_upload_path)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES)
    extracted_text = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Knowledge Document'
        verbose_name_plural = 'Knowledge Documents'
