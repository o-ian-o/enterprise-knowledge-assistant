from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from chat.rag_chain import RAGChain
import json

class TeamsWebhookView(APIView):
    permission_classes = [AllowAny] # In production, validate Teams HMAC token

    def post(self, request):
        try:
            data = request.data
            
            # Simple validation
            if data.get('type') != 'message':
                return Response(status=status.HTTP_200_OK)
                
            text = data.get('text', '')
            
            # Remove mention tags from text
            text = text.replace('<at>Knowledge Bot</at>', '').strip()
            
            if not text:
                return Response({
                    "type": "message",
                    "text": "Please ask a question."
                })
                
            rag_chain = RAGChain(retrieval_mode='rag')
            res = rag_chain.generate(text)
            
            # Build Adaptive Card for Teams
            card_payload = {
                "type": "message",
                "attachments": [
                    {
                        "contentType": "application/vnd.microsoft.card.adaptive",
                        "content": {
                            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                            "type": "AdaptiveCard",
                            "version": "1.3",
                            "body": [
                                {
                                    "type": "TextBlock",
                                    "text": res['answer'],
                                    "wrap": True
                                }
                            ]
                        }
                    }
                ]
            }
            
            sources = res.get('sources', [])
            if sources:
                source_facts = []
                for s in sources[:3]:
                    doc = s.get('document_title', 'Unknown')
                    page = s.get('page_number', 'N/A')
                    source_facts.append({
                        "title": "Document",
                        "value": f"{doc} (Page {page})"
                    })
                    
                card_payload['attachments'][0]['content']['body'].append({
                    "type": "FactSet",
                    "facts": source_facts
                })

            return Response(card_payload)
            
        except Exception as e:
            return Response({
                "type": "message",
                "text": f"Error processing request: {str(e)}"
            })
