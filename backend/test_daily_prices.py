import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import pandas as pd
from market_intelligence.src import live_prices as prices
from profit_optimisation.current_price_optimizer import validate_current_price


def sample(day="2026-12-14", modal=2000):
    return dict(state="Karnataka",district="Bengaluru South",market="Ramanagara APMC",commodity="Tomato",arrival_date=day,modal_price=modal,min_price=1500,max_price=2500)


@patch.object(prices,"today",lambda:"2026-12-14")
class Sync(TestCase):
    def setUp(self):
        self.hist=pd.DataFrame([["Tomato","Bengaluru","Ramanagara APMC",d,1500,2500,1900] for d in ("10/01/2026","01/10/2026")],columns=prices.FIELDS)

    def test_same_day_and_backup(self):
        for render,gov,provider in [([sample()],[],"Render"),([],[sample()],"Data.gov.in")]:
            r=prices.online("Tomato",render,gov).iloc[0]
            self.assertEqual((r.Provider,r.Data_Source,r.District),(provider,"LIVE_API","Bengaluru"))

    def test_stale_and_invalid(self):
        rows=[sample("2026-12-13"),sample("2026-12-15"),sample(modal=0),dict(sample(),state="Kerala")]
        self.assertFalse(prices.online("Tomato",rows,[]).Arrival_Date.eq(prices.today()).any())
        r=prices.get_current_prices("Tomato",self.hist).iloc[0]
        self.assertEqual((r.Data_Source,r.Arrival_Date),("HISTORICAL_FALLBACK","2026-10-01"))
        self.assertFalse(validate_current_price({"data_source":r.Data_Source})[0])

    def test_append_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"master.csv"
            self.hist.to_csv(path,index=False)
            with patch.object(prices,"MASTER_CSV",str(path)):
                data=prices.online("Tomato",[sample("2026-12-01"),sample("2026-01-10")],[])
                self.assertEqual(prices.update_master_csv_with_live(data),1)
                before=path.read_bytes()
                self.assertEqual(prices.update_master_csv_with_live(data),0)
                self.assertEqual(path.read_bytes(),before)
                after=pd.read_csv(path)
                self.assertEqual(after.Arrival_Date.tolist(),["10/01/2026","01/10/2026","01/12/2026"])
                self.assertEqual(after.Modal_Price.iloc[0],1900)

    def test_csv_only(self):
        from datetime import date
        from profit_optimisation import market_data_adapter as adapter
        from backend import market_insights as insights
        with tempfile.TemporaryDirectory() as tmp, patch("requests.sessions.Session.request") as net:
            path = Path(tmp)/"master.csv"
            with patch.object(adapter,"MASTER_CSV",path), patch.object(insights,"path",path), patch.object(insights,"today",prices.today):
                for day, value, ok in [("14/12/2026",1900,True),("13/12/2026",1900,False),
                                       ("15/12/2026",1900,False),("invalid",1900,False),
                                       ("14/12/2026",0,False),("14/12/2026",3000,False),
                                       ("14/12/2026",float("inf"),False)]:
                    df = self.hist.copy()
                    df.loc[2]=["Tomato","Bengaluru","Ramanagara APMC",day,1500,2500,value]
                    df.to_csv(path,index=False)
                    insights.latest.cache_clear()
                    row = adapter.get_all_crop_mandis("Tomato",1)[0]
                    self.assertEqual(validate_current_price(row,date(2026,12,14))[0],ok)
                    self.assertEqual(insights.markets("Tomato")[0]["source"],row["data_source"])
                    self.assertEqual(row["data_source"],"DAILY_CSV" if ok else "HISTORICAL_FALLBACK")
                net.assert_not_called()
