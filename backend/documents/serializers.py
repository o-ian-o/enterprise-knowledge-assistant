from rest_framework import serializers
from .models import Document, DocumentVersion, DocumentChunk

class DocumentChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentChunk
        fields = ['id', 'chunk_index', 'content', 'metadata', 'token_count', 'created_at']

class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ['id', 'version_number', 'file', 'checksum', 'chunk_count', 'processing_time_seconds', 'created_at']

class DocumentSerializer(serializers.ModelSerializer):
    current_version = DocumentVersionSerializer(read_only=True)
    
    class Meta:
        model = Document
        fields = ['id', 'user', 'title', 'description', 'file_type', 'status', 'created_at', 'updated_at', 'current_version']
        read_only_fields = ['user', 'status']

class DocumentUploadSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    file = serializers.FileField()
