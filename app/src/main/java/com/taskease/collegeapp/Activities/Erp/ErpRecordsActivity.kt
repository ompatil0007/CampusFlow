package com.taskease.collegeapp.Activities.Erp

import android.os.Bundle
import android.widget.*
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.button.MaterialButton
import com.google.android.material.card.MaterialCardView
import com.taskease.collegeapp.Constants.SharedPreferencesManager
import com.taskease.collegeapp.Model.Request.ErpRecordRequestModel
import com.taskease.collegeapp.Model.Response.ErpCreateResponseModel
import com.taskease.collegeapp.Model.Response.ErpRecordsResponseModel
import com.taskease.collegeapp.Retrofit.RetrofitInstance
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

/** Generic ERP module screen: records list with workflow status, search,
 *  and a create form generated from the module's field definitions.
 *  Staff see all records; students see only their own (enforced server-side). */
class ErpRecordsActivity : AppCompatActivity() {
    private lateinit var listBox: LinearLayout
    private var moduleKey: String = ""
    private var moduleTitle: String = "ERP"
    private var fields: List<List<String>> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        moduleKey = intent.getStringExtra("moduleKey") ?: ""
        moduleTitle = intent.getStringExtra("moduleTitle") ?: "ERP"
        fields = (intent.getStringExtra("fields") ?: "").split("|")
            .filter { it.isNotBlank() }.map { it.split(":") }
        title = moduleTitle

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(40, 40, 40, 40)
        }
        root.addView(TextView(this).apply {
            text = moduleTitle; textSize = 24f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
        })
        val search = EditText(this).apply { hint = "Search records"; isSingleLine = true }
        root.addView(search)
        root.addView(MaterialButton(this).apply {
            text = "＋ New $moduleTitle record"
            setOnClickListener { showCreateForm() }
        })
        val scroll = ScrollView(this)
        listBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(listBox)
        root.addView(scroll)
        setContentView(root)

        search.setOnEditorActionListener { _, _, _ -> load(search.text.toString()); true }
        load("")
    }

    private fun token() = "Bearer " +
        SharedPreferencesManager.getString(this, SharedPreferencesManager.TOKEN)

    private fun load(query: String) {
        RetrofitInstance.getInstance().erpRecords(token(), moduleKey, query)
            .enqueue(object : Callback<ErpRecordsResponseModel> {
                override fun onResponse(call: Call<ErpRecordsResponseModel>,
                                        response: Response<ErpRecordsResponseModel>) {
                    render(response.body()?.CONTENT?.items?.map {
                        Triple(it.title.orEmpty(), it.status.orEmpty(),
                            it.data?.entries?.joinToString(" · ") { e -> "${e.key}: ${e.value}" } ?: "")
                    } ?: emptyList())
                }
                override fun onFailure(call: Call<ErpRecordsResponseModel>, t: Throwable) {
                    render(emptyList())
                }
            })
    }

    private fun render(items: List<Triple<String, String, String>>) {
        listBox.removeAllViews()
        if (items.isEmpty()) {
            listBox.addView(TextView(this).apply {
                text = "Nothing here yet.\nRecords you create will appear here."
                textSize = 15f; setPadding(0, 48, 0, 0)
            }); return
        }
        items.forEach { (title, status, detail) ->
            val card = MaterialCardView(this).apply {
                radius = 40f; cardElevation = 3f
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT).apply { setMargins(0, 12, 0, 12) }
            }
            val inner = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL; setPadding(36, 28, 36, 28)
            }
            inner.addView(TextView(this).apply {
                text = title; textSize = 16f
                setTypeface(typeface, android.graphics.Typeface.BOLD)
            })
            inner.addView(TextView(this).apply { text = "Status: $status"; textSize = 13f })
            if (detail.isNotBlank())
                inner.addView(TextView(this).apply { text = detail; textSize = 13f })
            card.addView(inner)
            listBox.addView(card)
        }
    }

    private fun showCreateForm() {
        val form = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(48, 24, 48, 0)
        }
        val titleInput = EditText(this).apply { hint = "Title *"; isSingleLine = true }
        form.addView(titleInput)
        val inputs = fields.map { f ->
            val input = EditText(this).apply {
                hint = f.getOrNull(1) + if (f.getOrNull(3) == "true") " *" else ""
                isSingleLine = f.getOrNull(2) != "textarea"
                if (f.getOrNull(2) == "number")
                    inputType = android.text.InputType.TYPE_CLASS_NUMBER or
                        android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL
            }
            form.addView(input); f[0] to input
        }
        AlertDialog.Builder(this)
            .setTitle("New $moduleTitle record")
            .setView(ScrollView(this).apply { addView(form) })
            .setPositiveButton("Save") { _, _ ->
                val data = inputs.mapNotNull { (name, input) ->
                    input.text.toString().trim().takeIf { it.isNotEmpty() }?.let { name to it as Any }
                }.toMap()
                RetrofitInstance.getInstance()
                    .erpCreate(token(), moduleKey,
                        ErpRecordRequestModel(titleInput.text.toString().trim(), data = data))
                    .enqueue(object : Callback<ErpCreateResponseModel> {
                        override fun onResponse(call: Call<ErpCreateResponseModel>,
                                                response: Response<ErpCreateResponseModel>) {
                            Toast.makeText(this@ErpRecordsActivity,
                                response.body()?.MSG ?: "Saved", Toast.LENGTH_SHORT).show()
                            load("")
                        }
                        override fun onFailure(call: Call<ErpCreateResponseModel>, t: Throwable) {
                            Toast.makeText(this@ErpRecordsActivity,
                                "Could not save. Check required fields.", Toast.LENGTH_LONG).show()
                        }
                    })
            }
            .setNegativeButton("Cancel", null)
            .show()
    }
}
