from django.contrib import admin
from .models import Document, DocumentVersion, DocumentChunk

class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'file_type', 'status', 'created_at')
    list_filter = ('status', 'file_type')
    search_fields = ('title', 'description')

class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = ('document', 'version_number', 'chunk_count', 'created_at')
    search_fields = ('document__title',)

class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ('version', 'chunk_index', 'token_count')
    search_fields = ('content',)

admin.site.register(Document, DocumentAdmin)
admin.site.register(DocumentVersion, DocumentVersionAdmin)
admin.site.register(DocumentChunk, DocumentChunkAdmin)
