// Copyright (c) 2025, Hussain and contributors
// For license information, please see license.txt

frappe.query_reports["Gender & Age Insights"] = {
	filters: [
	  {
		fieldname: "gender",
		label: "Filter by Gender",
		fieldtype: "Select",
		options: ["", "Male", "Female"], // blank = All
		default: "",
	  },
	  {
		fieldname: "chart_mode",
		label: "Chart Mode",
		fieldtype: "Select",
		options: ["Age Buckets", "Gender Share"],
		default: "Age Buckets",
	  },
	],
  };