from .models import EvaluationRun, EvaluationResult
from .metrics import evaluate_response
from chat.rag_chain import RAGChain
import time

class ComparisonRunner:
    def __init__(self, questions: list[dict]):
        # questions format: [{"question": "What is PTO?", "expected_answer": "..."}]
        self.questions = questions

    def run_comparison(self):
        run = EvaluationRun.objects.create(
            name=f"Comparison Run {time.strftime('%Y-%m-%d %H:%M')}",
            method='comparison',
            num_questions=len(self.questions),
            status='running'
        )
        
        tfidf_chain = RAGChain(retrieval_mode='tfidf')
        rag_chain = RAGChain(retrieval_mode='rag')
        
        stats = {
            "tfidf": {"faith": [], "rel": [], "hal": [], "prec": [], "time": []},
            "rag": {"faith": [], "rel": [], "hal": [], "prec": [], "time": []}
        }
        
        for q in self.questions:
            query = q['question']
            expected = q.get('expected_answer')
            
            # TF-IDF
            t0 = time.time()
            res_tfidf = tfidf_chain.generate(query)
            t_tfidf = (time.time() - t0) * 1000
            
            ctx_tfidf = "\n".join([c['content_preview'] for c in res_tfidf['sources']])
            eval_tfidf = evaluate_response(query, res_tfidf['answer'], ctx_tfidf, expected)
            
            EvaluationResult.objects.create(
                run=run,
                question=query,
                expected_answer=expected,
                actual_answer=res_tfidf['answer'],
                retrieved_context=ctx_tfidf,
                faithfulness_score=eval_tfidf['faithfulness'],
                relevancy_score=eval_tfidf['relevancy'],
                hallucination_score=eval_tfidf['hallucination'],
                context_precision_score=eval_tfidf['context_precision'],
                response_time_ms=t_tfidf,
                method_used='tfidf'
            )
            
            # RAG
            t0 = time.time()
            res_rag = rag_chain.generate(query)
            t_rag = (time.time() - t0) * 1000
            
            ctx_rag = "\n".join([c['content_preview'] for c in res_rag['sources']])
            eval_rag = evaluate_response(query, res_rag['answer'], ctx_rag, expected)
            
            EvaluationResult.objects.create(
                run=run,
                question=query,
                expected_answer=expected,
                actual_answer=res_rag['answer'],
                retrieved_context=ctx_rag,
                faithfulness_score=eval_rag['faithfulness'],
                relevancy_score=eval_rag['relevancy'],
                hallucination_score=eval_rag['hallucination'],
                context_precision_score=eval_rag['context_precision'],
                response_time_ms=t_rag,
                method_used='rag'
            )
            
            # Accumulate stats
            for metric in ['faithfulness', 'relevancy', 'hallucination', 'context_precision']:
                stats['tfidf'][metric[:4]].append(eval_tfidf[metric])
                stats['rag'][metric[:4]].append(eval_rag[metric])
            stats['tfidf']['time'].append(t_tfidf)
            stats['rag']['time'].append(t_rag)

        import numpy as np
        # We store the combined averages on the run object (could be customized to just store RAG or just comparison metadata)
        run.avg_faithfulness = np.mean(stats['rag']['faith'])
        run.avg_relevancy = np.mean(stats['rag']['rel'])
        run.avg_hallucination_score = np.mean(stats['rag']['hal'])
        run.avg_context_precision = np.mean(stats['rag']['prec'])
        run.avg_response_time_ms = np.mean(stats['rag']['time'])
        run.status = 'completed'
        from django.utils import timezone
        run.completed_at = timezone.now()
        run.save()
        
        return run.id
