from django.contrib import admin
from .models import ChatRule, ChatLog, WelcomeMessage, FallbackResponse, ScrapedKnowledge, KnowledgeDocument


@admin.register(ChatRule)
class ChatRuleAdmin(admin.ModelAdmin):
    list_display = ('keyword', 'category', 'is_active', 'created_at')
    list_filter = ('is_active', 'category')
    search_fields = ('keyword', 'response')
    list_editable = ('is_active',)


@admin.register(ChatLog)
class ChatLogAdmin(admin.ModelAdmin):
    list_display = ('short_message', 'source', 'created_at')
    list_filter = ('source', 'created_at')
    search_fields = ('user_message', 'bot_response')
    readonly_fields = ('user_message', 'bot_response', 'source', 'created_at')

    def short_message(self, obj):
        return obj.user_message[:60]
    short_message.short_description = 'User Message'


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'file_type', 'is_active', 'uploaded_at', 'text_length')
    list_filter = ('file_type', 'is_active')
    search_fields = ('title', 'extracted_text')
    list_editable = ('is_active',)
    readonly_fields = ('extracted_text', 'uploaded_at')

    def text_length(self, obj):
        return f"{len(obj.extracted_text):,} chars"
    text_length.short_description = 'Extracted Text'


@admin.register(ScrapedKnowledge)
class ScrapedKnowledgeAdmin(admin.ModelAdmin):
    list_display = ('short_query', 'short_answer', 'hit_count', 'scraped_at')
    search_fields = ('query', 'answer')
    readonly_fields = ('scraped_at', 'hit_count')
    ordering = ('-hit_count',)

    def short_query(self, obj):
        return obj.query[:60]
    short_query.short_description = 'Query'

    def short_answer(self, obj):
        return obj.answer[:80]
    short_answer.short_description = 'Answer'


@admin.register(WelcomeMessage)
class WelcomeMessageAdmin(admin.ModelAdmin):
    list_display = ('message',)


@admin.register(FallbackResponse)
class FallbackResponseAdmin(admin.ModelAdmin):
    list_display = ('message',)
