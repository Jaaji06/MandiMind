/// <reference types="node" />
import { test, expect } from "@playwright/test";
test("History opens the original dashboard without rerunning", async ({
  page: p,
}) => {
  await p.addInitScript(() =>
    Object.defineProperty(navigator, "geolocation", {
      value: { getCurrentPosition: (_: unknown, deny: () => void) => deny() },
    }),
  );
  const village = {
    id: "a".repeat(64),
    district: "Ramanagara",
    display_name: "Bidadi, Ramanagara, Karnataka",
    name: "Bidadi",
    latitude: 12.8,
    longitude: 77.4,
  };
  await p.route("**/api/locations/search*", (r) =>
    r.fulfill({ json: [village] }),
  );
  await p.route("**/api/locations/resolve*", (r) =>
    r.fulfill({ json: village }),
  );
 const requests:any[]=[];
 await p.route("**/api/recommendation",r=>{
  const body=r.request().postDataJSON();requests.push(body);
  const best={mandi_name:"Bhadravathi APMC",district:"Shivamogga",selling_date:"2026-12-29",net_profit:29073.50,data_source:"FORECAST",road_distance_km:2,total_expenses:500,selling_price_per_quintal:3100,risk_assessment:{overall_risk:"MEDIUM"}};
  return r.fulfill({json:{summary:{analysis_id:"item1",created_at:"2026-12-28T11:33:01Z",mode:"real",crop:"Beans",district:"Ramanagara",mandi:best.mandi_name,profit:best.net_profit,reliability:{stale:0}},analytical_result:{decision:"WAIT_AND_SELL",best_selling_option:best,ranked_selling_options:[best],excluded_options:[],warnings:[],reference_date:"2026-12-28"},markets:[best],forecasts:{},inputs:body,breakdown:{}}});
 });
 await p.route("**/api/history",r=>r.fulfill({json:{available:true,items:[{analysis_id:"old",mode:"real",crop:"Onion",district:"Kolar",created_at:"2026-12-27T10:00:00Z",explanation:"Saved old decision"}]}}));
 await p.route("**/api/catalog",r=>r.fulfill({json:{crops:["Beans"],districts:["Ramanagara"]}}));
 await p.route("**/api/config",r=>r.fulfill({json:{accounts:false}}));
 await p.route("**/*.png",r=>r.abort());
 p.on("pageerror",e=>console.log(e.message));
 await p.goto("/#/analyse");
 const field=(k:string)=>p.locator('[name="'+k+'"]');
 await field("crop").selectOption("Beans");
 await field("crop").press("Enter");
 await expect(field("quantity")).toBeFocused();
 await field("quantity").fill("2.5");
 await p.keyboard.press("Enter");
 await expect(p.getByLabel("Unit")).toBeFocused();
 await p.getByLabel("Unit").selectOption("q");
 await p.keyboard.press("Enter");
 await field("harvest_date").fill("2026-12-27");
 await p.keyboard.press("Enter");
 const district=p.getByLabel("District",{exact:true});
 await expect(district).toBeFocused();
 await district.selectOption("Ramanagara");
 await p.keyboard.press("Enter");
 const villageInput=p.getByLabel("Village, town or city");
 await expect(villageInput).toBeFocused();
 await villageInput.fill("Bid");
 await expect(p.getByText(village.display_name)).toBeVisible();
 await p.keyboard.press("Enter");
 await p.keyboard.press("Enter");
 await expect(field("max_storage_days")).toBeFocused();
 for(const k of ["max_storage_days","existing_spoilage_rate","daily_spoilage_rate","max_distance_km","fixed_transport_charge","transport_cost_per_km","storage_cost_per_quintal_per_day","handling_cost_per_quintal","other_costs"]){
   await expect(field(k)).toBeFocused();
   if(k==="max_distance_km")await field(k).fill("17");
   await p.keyboard.press("Enter");
 }
 expect(requests.length).toBe(0);
 await p.keyboard.press("Enter");
 const edit=p.getByText("← Edit inputs");
 await expect(edit).toBeVisible();
 await p.evaluate(()=>{ location.hash="/history"; });
 await p.getByRole("link",{name:/Beans · Ramanagara/}).click();
 await expect(p.locator(".verdict h1")).toContainText("Bhadravathi APMC");
 await expect(p.locator(".tabs button")).toHaveCount(5);
 await p.locator(".tabs button").last().click();
 await expect(p.getByText(/Price risk reflects/)).toBeVisible();
 await p.getByText("Edit inputs",{exact:true}).click();
 await expect(field("quantity")).toHaveValue("2.5");
 await p.goBack();
 await expect(p.locator(".verdict h1")).toContainText("Bhadravathi APMC");
 await p.reload();
 await expect(p.locator(".verdict h1")).toContainText("Bhadravathi APMC");
 expect(await p.evaluate(()=>sessionStorage.mmGuestDetailsV1)).not.toContain("farmer_coordinates");
 await p.getByText("← Analysis history").click();
 await p.getByRole("link",{name:/Onion · Kolar/}).click();
 await expect(p.getByText("Saved old decision")).toBeVisible();
 expect(requests.length).toBe(1);
});
