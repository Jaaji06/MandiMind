import json
from unittest import TestCase
from unittest.mock import patch
from . import advisory, explain, graph


def example():
    best = dict(mandi_name="Ranebennur APMC", selling_date="2026-12-15",
                selling_price_per_quintal=3147, total_expenses=702.50, net_profit=30452.80,
                storage_days=1, data_source="FORECAST", saleable_quantity=9.9,
                risk_assessment={"overall_risk":"MEDIUM"})
    alt = dict(best,mandi_name="Mundargi APMC", selling_price_per_quintal=3157,
               total_expenses=2087.75, net_profit=29166.55)
    return dict(analytical_result=dict(best_selling_option=best,ranked_selling_options=[best,alt],
                decision="WAIT_AND_SELL",explanation="Estimated return",status="SUCCESS"),
                inputs={"farmer_location":"secret village","phone":"private"},
                breakdown={"Ranebennur APMC2026-12-15":dict(transport_cost=522.50,storage_cost=0)})


PLAN = {"focus":["higher_quote","expenses"]}


class Guidance(TestCase):
    def test_price_and_no_today(self):
        facts = advisory.evidence(example())
        self.assertIn("no_today",facts)
        self.assertNotIn("waiting",facts)
        answer = advisory.compose(facts,PLAN)
        for lang in ('en','kn'):
            text = ' '.join(answer[lang]['lines'])
            for value in ('₹30,452.80','₹1,286.25','Mundargi APMC','₹522.50'):
                self.assertIn(value,text)

    def test_timing(self):
        for amount,key in [(10,'waiting'),(-1,'today'),(0,'tie')]:
            data = example()
            data['analytical_result']['benefit_of_waiting'] = amount
            self.assertIn(key,advisory.evidence(data))

    def test_empty(self):
        for status,topic in [('NO_PROFITABLE_SELLING_OPTIONS','costs'),('NO_ELIGIBLE_SELLING_OPTIONS','eligibility')]:
            self.assertEqual(list(advisory.evidence(dict(analytical_result=dict(status=status)))),[topic])

    def test_invalid_generation(self):
        data = example()
        state = dict(data=data,facts=explain.context(data))
        for plan in [dict(PLAN,focus=['waiting']),dict(PLAN,en='What price is ₹9000?'),
                     dict(PLAN,kn='ಹಣ ಕಳುಹಿಸಿ'),dict(PLAN,en='What price and OTP should I share?'),
                     dict(PLAN,extra=True), None]:
            with patch.object(explain,'generate',return_value=plan):
                self.assertEqual(graph.gemini(state),{})
            self.assertEqual(graph.fallback(state)['source'],'Template')

    @patch.dict('os.environ',GEMINI_API_KEY='example',GEMINI_MODEL='example')
    def test_sdk_payload(self):
        data = example()
        with patch('google.genai.Client') as client:
            call = client.return_value.__enter__.return_value.models.generate_content
            call.return_value.text = json.dumps(PLAN)
            result = graph.gemini(dict(data=data,facts=explain.context(data)))
            self.assertEqual(result['source'],'Gemini')
            sent = json.loads(call.call_args.kwargs['contents'])
            self.assertEqual(set(sent),{'topics','risk','forecast','has_storage','higher_expenses_at_alternative'})
            for value in ['secret village','private','Ranebennur','30452','2026-12']:
                self.assertNotIn(value,json.dumps(sent))
