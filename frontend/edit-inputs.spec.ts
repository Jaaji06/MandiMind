/// <reference types="node" />
import { test, expect } from "@playwright/test";
test("Enter navigation and Back keep the original analysis inputs", async ({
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
  return r.fulfill({json:{summary:{mode:"real",crop:"Beans",district:"Ramanagara",reliability:{stale:0}},analytical_result:{ranked_selling_options:[],excluded_options:[],warnings:[],reference_date:"2026-12-28"},markets:[],forecasts:{},inputs:body,breakdown:{}}});
 });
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
 await p.goBack();
 await expect(field("quantity")).toHaveValue("2.5");
 await expect(p.getByLabel("Unit")).toHaveValue("q");
 await expect(field("max_distance_km")).toHaveValue("17");
 await expect(villageInput).toHaveValue("Bidadi");
 await field("quantity").fill("5");
 await p.getByText("Find the best mandi").click();
 await edit.click();
 await expect(field("quantity")).toHaveValue("5");
 expect(requests[1]).toEqual({...requests[0],quantity_quintals:5});
 expect(requests[1].farmer_coordinates).toEqual([12.8,77.4]);
 await p.getByText("Find the best mandi").click();
 await p.getByText("New analysis",{exact:true}).click();
 await expect(field("quantity")).toHaveValue("");
});
