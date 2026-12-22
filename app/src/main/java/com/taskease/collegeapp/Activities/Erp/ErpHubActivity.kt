package com.taskease.collegeapp.Activities.Erp

import android.content.Intent
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.widget.*
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.card.MaterialCardView
import com.taskease.collegeapp.Constants.SharedPreferencesManager
import com.taskease.collegeapp.Model.Response.ErpModule
import com.taskease.collegeapp.Model.Response.ErpModulesResponseModel
import com.taskease.collegeapp.Retrofit.RetrofitInstance
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

/** ERP hub: searchable grid of every module the signed-in role may use.
 *  Modules come from GET /erp/modules, so new backend modules appear here
 *  automatically with no app update. */
class ErpHubActivity : AppCompatActivity() {
    private lateinit var grid: GridLayout
    private var modules: List<ErpModule> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(40, 40, 40, 40)
        }
        root.addView(TextView(this).apply {
            text = "Campus ERP"; textSize = 26f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
        })
        root.addView(TextView(this).apply {
            text = "Academics, accounts, exams, hostel and more — in one place."
            textSize = 14f; setPadding(0, 8, 0, 24)
        })
        val search = EditText(this).apply {
            hint = "Search Module"; isSingleLine = true
            contentDescription = "Search Module"
        }
        root.addView(search)
        val scroll = ScrollView(this)
        grid = GridLayout(this).apply { columnCount = 3; setPadding(0, 24, 0, 0) }
        scroll.addView(grid)
        root.addView(scroll)
        setContentView(root)

        search.addTextChangedListener(object : TextWatcher {
            override fun afterTextChanged(s: Editable?) = render(s?.toString().orEmpty())
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
        })
        load()
    }

    private fun load() {
        val token = SharedPreferencesManager.getString(this, SharedPreferencesManager.TOKEN)
        RetrofitInstance.getInstance().erpModules("Bearer $token", "")
            .enqueue(object : Callback<ErpModulesResponseModel> {
                override fun onResponse(call: Call<ErpModulesResponseModel>,
                                        response: Response<ErpModulesResponseModel>) {
                    modules = response.body()?.CONTENT ?: emptyList()
                    render("")
                    if (modules.isEmpty())
                        Toast.makeText(this@ErpHubActivity,
                            "Nothing here yet — check your connection.", Toast.LENGTH_LONG).show()
                }
                override fun onFailure(call: Call<ErpModulesResponseModel>, t: Throwable) {
                    Toast.makeText(this@ErpHubActivity,
                        "Could not load ERP modules.", Toast.LENGTH_LONG).show()
                }
            })
    }

    private fun render(query: String) {
        grid.removeAllViews()
        val q = query.trim().lowercase()
        modules.filter { q.isEmpty() ||
            (it.title.orEmpty() + " " + it.description.orEmpty()).lowercase().contains(q) }
            .forEach { mod ->
                val card = MaterialCardView(this).apply {
                    radius = 48f; cardElevation = 4f; isClickable = true; isFocusable = true
                    contentDescription = mod.title
                    layoutParams = GridLayout.LayoutParams().apply {
                        width = 0; columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                        setMargins(10, 10, 10, 10)
                    }
                    setOnClickListener {
                        startActivity(Intent(this@ErpHubActivity, ErpRecordsActivity::class.java)
                            .putExtra("moduleKey", mod.key)
                            .putExtra("moduleTitle", mod.title)
                            .putExtra("studentCreate", mod.studentCreate ?: false)
                            .putExtra("fields", mod.fields?.joinToString("|") {
                                "${it.name}:${it.label}:${it.type}:${it.required}" } ?: ""))
                    }
                }
                val inner = LinearLayout(this).apply {
                    orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                    setPadding(16, 36, 16, 36)
                }
                inner.addView(TextView(this).apply {
                    text = mod.icon ?: "▦"; textSize = 30f; gravity = Gravity.CENTER
                })
                inner.addView(TextView(this).apply {
                    text = mod.title; textSize = 14f; gravity = Gravity.CENTER
                    setTypeface(typeface, android.graphics.Typeface.BOLD)
                })
                card.addView(inner)
                grid.addView(card)
            }
    }
}
