from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.files.base import ContentFile
import hashlib
import time

from .models import Document, DocumentVersion, DocumentChunk
from .serializers import DocumentSerializer, DocumentUploadSerializer, DocumentChunkSerializer, DocumentVersionSerializer
from .parsers import get_parser
from .chunkers import RecursiveChunker
from embeddings.services import EmbeddingService

class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user).order_by('-created_at')

    @action(detail=False, methods=['post'], serializer_class=DocumentUploadSerializer)
    def upload(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        if serializer.is_valid():
            file_obj = serializer.validated_data['file']
            title = serializer.validated_data['title']
            description = serializer.validated_data.get('description', '')
            file_ext = file_obj.name.split('.')[-1].lower()

            document = Document.objects.create(
                user=request.user,
                title=title,
                description=description,
                file_type=file_ext,
                original_file=file_obj,
                status='processing'
            )

            # Process synchronously for now
            self._process_document(document, file_obj)

            return Response(DocumentSerializer(document).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def chunks(self, request, pk=None):
        document = self.get_object()
        version = document.current_version
        if not version:
            return Response({"detail": "No versions found"}, status=status.HTTP_404_NOT_FOUND)
        
        chunks = version.chunks.all()
        page = self.paginate_queryset(chunks)
        if page is not None:
            serializer = DocumentChunkSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = DocumentChunkSerializer(chunks, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def versions(self, request, pk=None):
        document = self.get_object()
        versions = document.versions.all().order_by('-version_number')
        serializer = DocumentVersionSerializer(versions, many=True)
        return Response(serializer.data)

    def _process_document(self, document, file_obj):
        start_time = time.time()
        try:
            # Hash
            file_obj.seek(0)
            checksum = hashlib.sha256(file_obj.read()).hexdigest()
            file_obj.seek(0)

            version_number = document.versions.count() + 1
            version = DocumentVersion.objects.create(
                document=document,
                version_number=version_number,
                file=file_obj,
                checksum=checksum
            )

            # Parse
            parser = get_parser(document.file_type)
            parsed_data = parser.parse(file_obj)

            # Chunk
            chunker = RecursiveChunker()
            chunk_data = chunker.process_parsed_data(parsed_data)

            # Save chunks
            chunks_to_create = []
            for i, item in enumerate(chunk_data):
                chunks_to_create.append(
                    DocumentChunk(
                        version=version,
                        chunk_index=i,
                        content=item['content'],
                        metadata=item['metadata'],
                        token_count=item['token_count']
                    )
                )
            
            DocumentChunk.objects.bulk_create(chunks_to_create)
            
            version.chunk_count = len(chunks_to_create)
            
            # Embed
            # (Requires embeddings app)
            from embeddings.services import EmbeddingService
            service = EmbeddingService()
            service.embed_document_chunks(version.id)

            version.processing_time_seconds = time.time() - start_time
            version.save()

            document.status = 'ready'
            document.save()

        except Exception as e:
            document.status = 'error'
            document.description = f"Error processing: {str(e)}"
            document.save()
