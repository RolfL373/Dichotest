from flask import Flask, render_template, request, redirect, url_for,send_file, session, flash
from flask_bootstrap import Bootstrap5
import tempfile
import pandas as pd
# Configure matplotlib to use non-GUI backend BEFORE importing pyplot
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import math
from datetime import datetime
import csv
import os
from io import BytesIO, TextIOWrapper
from dicho_data import (sound_files, codage, tr_index, di_index, tab_paires, client_header, patient_header,
                        reference_ages, reference_values, confidence_intervals,bloc_size)

app = Flask(__name__)
app.secret_key='1234'
Bootstrap5(app)

def get_index_list():
    if 'index_list' not in session:
        session['index_list'] = []
    return session['index_list']

def set_index_list(indexes):
    session['index_list'] = indexes

def get_register_flag():
    return session.get('register_flag', False)

def set_register_flag(value):
    session['register_flag'] = value

def get_data_saved_flag():
    return session.get('data_saved_flag', False)

def set_data_saved_flag(value):
    session['data_saved_flag'] = value
UPLOAD_FOLDER=tempfile.gettempdir()

def get_dicho_results():
    if 'dicho_results' not in session:
        session['dicho_results'] = [client_header]
    return session['dicho_results']

def set_dicho_results(results):
    session['dicho_results'] = results

@app.route('/logout')
def logout():
    # Check if there's unsaved test data
    results = get_dicho_results()
    has_test_data = len(results) > 1  # More than just header means there's test data
    has_unsaved_data = has_test_data and not get_data_saved_flag()
    
    # Get confirmation parameter
    confirmed = request.args.get('confirmed', 'false').lower() == 'true'
    
    if has_unsaved_data and not confirmed:
        # Render simple logout page with JavaScript alert
        return render_template('logout.html', show_unsaved_warning=True)
    
    # Proceed with logout
    # Clear all session data
    session.clear()
    
    # Reset all session values
    set_index_list([])
    set_register_flag(False)
    set_data_saved_flag(False)
    
    # Return the logout success page
    return render_template('logout.html', show_unsaved_warning=False)

@app.route('/new_test')
def new_test():
    """Clear test data but keep patient registration for a new test with same patient"""
    
    # Check if there's a registered patient first
    if 'user_data' not in session or not session['user_data']:
        flash("Veuillez enregistrer les données du patient avant de commencer un nouveau test", "warning")
        return redirect(url_for('register'))
    
    # Keep user_data but clear test-related session data
    user_data = session['user_data']
    # Only clear specific session keys, not everything
    session.pop('index', None)  # Clear test index
    session['index'] = 0  # Reset to start
    
    # Clear test results but keep patient registered
    set_dicho_results([client_header])
    
    set_data_saved_flag(False)
    flash("Nouveau test initialisé pour le même patient", "info")
    return redirect(url_for('home'))

def calculate_age(b_date):
    birthdate = datetime.strptime(b_date, "%d/%m/%Y")
    today = datetime.today()
    age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
    age = 15 if age > 11 else age
    return age

def test_nan(element):
    if pd.isna(element):
        return True
    else:
        return False

def select_elements(pairs):
    pair_list = []
    index_list=[]
    for l in range(0, len(pairs)):
        el = pairs.iloc[l].tolist()[2]
        ix = pairs.iloc[l].name
        if not test_nan(el):
            pair_list.append(el)
            index_list.append(int(ix))
    set_index_list(index_list)

    return pair_list

def test_equality(lst):
    equality = all(x == lst[0] for x in lst)
    return equality

def opposite(l1, l2):
    if len(l1) == 0 or len(l2) == 0:
        return False
    if l1[0] == l2[0]:
        return False
    else:
        return True

def calc_lambda(vois, data):

    # Extract replies into a new dataframe; exclude NaN values and convert to list
    data_L = data[data.CODAGE == vois]["REPONSE"]
    data_L_list = data_L.dropna().tolist()
    # Calculate the lambda values for each data sample
    n_d = data_L_list.count("D")
    n_g = data_L_list.count("G")
    session["n_dicho"] = len(data_L)
    session["n_valid"] = n_d + n_g

    return math.log((n_d + 1) / (n_g + 1))

def plot_result(age,value):

    # Plot the reference value and the analysis results
    plt.figure(figsize=(8,6))
    plt.plot(reference_ages, reference_values, label='Référence', color='blue')
    plt.fill_between(
        reference_ages,
        [v - ci for v, ci in zip(reference_values, confidence_intervals)],
        [v + ci for v, ci in zip(reference_values, confidence_intervals)],
        color='blue', alpha=0.2, label='Intervalle de confiance'
    )
    plt.scatter(age, value, color='red', label='Point de données', zorder=5)
    plt.title('Comparaison avec les données de référence et intervalles de confiance')
    plt.xlabel('Âge')
    plt.ylabel('Lambda-L')
    plt.legend()
    plt.grid(True)

    # Save the plot as a static image
    plot_path = os.path.join('static', 'plot.png')
    plt.savefig(plot_path)
    plt.close()


@app.route('/')
def home():
    return render_template("index.html")


@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        # CLEAR ALL PREVIOUS DATA when registering a new patient
        session.clear()        # Clear all session data
        session['index'] = 0   # Reset index
        set_data_saved_flag(False)  # Reset saved flag for new patient
        
        x = datetime.now()     # Current date and time
        yy = x.strftime("%y")  # Last two digits of the year
        mm = x.strftime("%m")  # Month
        dd = x.strftime("%d")  # Day

        # Get the data from the form
        data = request.form
        last_name = data["last_name"]
        birth_date = data["birthDate"]
        age=calculate_age(birth_date)    #returns "15"  if age > 11
        # Format the birth date as DDMMYYYY
        birth_date_formatted = datetime.strptime(birth_date, "%d/%m/%Y").strftime("%d%m%Y")
        # Construct the filename with current date, last name, and birth date
        filename = f"{yy}{mm}{dd}_{last_name}_{birth_date_formatted}.csv"

        user_data={
                "first_name": data['first_name'],
                "last_name": data["last_name"],
                "birth_date": data["birthDate"],
                "gender": data["gender"],
                "handedness": data["handedness"],
                "age": age,
                "filename": filename
                   }
        session["user_data"] = user_data
        set_register_flag(True)
        print("in register", get_register_flag())

        # If file already exists, delete it; then create/initialize new file with header
        if os.path.exists(filename):
            os.remove(filename)

        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            # Write patient data header and data
            writer.writerow(patient_header)
            writer.writerow([
                user_data["first_name"],
                user_data["last_name"], 
                user_data["birth_date"],
                user_data["gender"],
                user_data["handedness"],
                user_data["age"],
                user_data["filename"]
            ])
            # Write empty row to separate patient data from test data
            writer.writerow([])
            # Write test data header
            writer.writerow(client_header)

        set_dicho_results([client_header])
        flash("Nouveau patient enregistré avec succès", "success")
        return redirect(url_for("home"))

    return render_template("register.html")

@app.route('/training')
def training():
    session['training_index'] = 0
    index = session['training_index']
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/play_training')
def play_training():
    # Check if 'training_index' exists in session, if not initialize it
    if 'training_index' not in session:
        session['training_index'] = 0
    index = session['training_index']+1
    if index >= len(tr_index):
        index = 0  # Reset the index if it goes out of bounds
    session['training_index'] = index
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/dicho_test')
def dicho_test():
    # Check if user has registered (user_data should exist in session)
    if 'user_data' not in session:
        flash("Veuillez enregistrer les données du patient avant de commencer le test", "warning")
        return redirect(url_for('register'))
    
    # If starting a fresh test (no test data yet), clear any old test data
    # but keep the header if it exists
    results = get_dicho_results()
    if len(results) <= 1:
        session['index'] = 0
    elif len(results) > 1:  # More than just header
        # Ask user if they want to restart (could be implemented later)
        # For now, we'll keep existing behavior, but this alerts us to the issue
        pass
        
    # Check if 'index' exists in session, if not initialize it
    if 'index' not in session:
        session['index'] = 0
    index = session['index']
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)


@app.route('/play_dicho',methods=['GET', 'POST'])
def play_dicho():
    # Check if user has registered (user_data should exist in session)
    if 'user_data' not in session:
        flash("Veuillez enregistrer les données du patient avant de commencer le test", "warning")
        return redirect(url_for('register'))
    
    # Check if 'index' exists in session, if not initialize it
    if 'index' not in session:
        session['index'] = 0
    index = session['index']
    if index >= len(di_index):
        session['index'] = 0  # Reset the index if it goes out of bounds
        index=session['index']

    if request.method == "POST":
        data = request.form
        choice = data.get("option")
        bloc=int(index/bloc_size+1)
        stimulus=sound_files[di_index[index]].split(".")[0]
        code=codage[di_index[index]]
        c_data = [str(index+1), f"bloc "+str(bloc), str(stimulus),choice, "", "", "", "", code]

        # Check if dicho_results has any data before trying to access the last element
        results = get_dicho_results()
        if len(results) > 0 and c_data[0] == results[-1][0]:   #if the 'BACK' option has been chosen, overwrite last result
            results[-1] = c_data
        else:
            results.append(c_data)
        set_dicho_results(results)
            
        # Mark data as unsaved when new test data is added
        set_data_saved_flag(False)

        session['index'] = index+1
        return redirect(url_for("play_dicho", index=index))
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)

@app.route('/download_csv',methods=['GET'])
def download_csv():

    output = BytesIO()
    wrapper = TextIOWrapper(output, 'utf-8', newline='')
    writer = csv.writer(wrapper)
    
    # Write patient data header and information
    user_data = session.get("user_data", {})
    writer.writerow(patient_header)
    writer.writerow([
        user_data.get("first_name", ""),
        user_data.get("last_name", ""),
        user_data.get("birth_date", ""),
        user_data.get("gender", ""),
        user_data.get("handedness", ""),
        user_data.get("age", ""),
        user_data.get("filename", "")
    ])
    # Write empty row to separate patient data from test data
    writer.writerow([])
    
    # Write test data
    results = get_dicho_results()
    for row in results:
        writer.writerow(row)
    
    wrapper.flush()
    output.seek(0)
    wrapper.detach()

    # Mark data as saved
    set_data_saved_flag(True)

    filename = user_data.get("filename", "dicho_results.csv")
    return send_file(output, mimetype='text/csv', download_name=filename, as_attachment=True)

@app.route('/save_and_logout')
def save_and_logout():
    """Save CSV data and then logout"""
    
    # First, trigger CSV download if there's data
    results = get_dicho_results()
    if len(results) > 1:  # Has test data
        # Create the CSV data
        output = BytesIO()
        wrapper = TextIOWrapper(output, 'utf-8', newline='')
        writer = csv.writer(wrapper)
        
        # Write patient data header and information
        user_data = session.get("user_data", {})
        writer.writerow(patient_header)
        writer.writerow([
            user_data.get("first_name", ""),
            user_data.get("last_name", ""),
            user_data.get("birth_date", ""),
            user_data.get("gender", ""),
            user_data.get("handedness", ""),
            user_data.get("age", ""),
            user_data.get("filename", "")
        ])
        # Write empty row to separate patient data from test data
        writer.writerow([])
        
        # Write test data
        for row in results:
            writer.writerow(row)
        
        wrapper.flush()
        output.seek(0)
        wrapper.detach()

        filename = user_data.get("filename", "dicho_results.csv")
        
        # Clear session data after preparing CSV
        session.clear()
        
        # Return CSV file download
        return send_file(output, mimetype='text/csv', download_name=filename, as_attachment=True)
    else:
        # No data to save, just logout
        return redirect(url_for('logout', confirmed='true'))

@app.route("/select_data", methods=['GET', 'POST'])
def select_data():
    print("in select data", get_register_flag())
    
    # Only create current data file if we have test data (more than just header)
    results = get_dicho_results()
    if len(results) > 1:  
        data_current=pd.DataFrame(results[1:],columns=client_header)
        filename="dicho_results.csv"
        file_path=os.path.join(UPLOAD_FOLDER, filename)
        data_current.to_csv(file_path, index=False)
    else:
        file_path = None

    if request.method == "POST":    # archived file has been selected and is uploaded
        file = request.files['file']
        # Ensure the file is a .csv file
        if file and file.filename.endswith('.csv'):
            # Save the file to a temporary folder
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(file_path)

            # Create dummy user data for the result display
            user_data = {
                "first_name": "",
                "last_name": file.filename,
                "birth_date": "15",
                "gender": "",
                "handedness": "",
                "age": 15,
                "filename": file.filename
            }
            session["user_data"] = user_data
            set_register_flag(False)

            # Redirect to analyse_data and pass the file path as a URL parameter
            return redirect(url_for('analyse_data', file_path=file_path))

    return render_template("select_data.html", file_path=file_path, registered=get_register_flag())


@app.route("/analyse", methods=['GET', 'POST'])
def analyse_data():
    file_path = request.args.get('file_path')
    is_external_file = False  # Initialize outside the try block
    
    if file_path and os.path.exists(file_path):
        # Read the CSV file properly - distinguish between current session and external files
        try:
            # First, read the entire file to find where test data starts
            with open(file_path, 'r') as f:
                lines = f.readlines()
            
            # Check if this is a current session file (only test data) or external file (patient + test data)
            patient_data = {}
            
            # Look for patient header to determine file type
            for line in lines:
                if 'PRENOM' in line and 'NOM' in line and 'DATE_NAISSANCE' in line:
                    is_external_file = True
                    break
            
            if is_external_file:
                # External file: Extract patient data (should be in line 2, after patient header in line 1)
                if len(lines) >= 2:
                    patient_values = lines[1].strip().split(',')
                    if len(patient_values) >= 7:
                        patient_data = {
                            "first_name": patient_values[0],
                            "last_name": patient_values[1],
                            "birth_date": patient_values[2],
                            "gender": patient_values[3],
                            "handedness": patient_values[4],
                            "age": int(patient_values[5]) if patient_values[5].isdigit() else 15,
                            "filename": patient_values[6]
                        }
                
                # Find the line with client_header (test data header)
                test_data_start = None
                for i, line in enumerate(lines):
                    if 'INDEX' in line and 'BLOC' in line and 'STIMULUS' in line:
                        test_data_start = i
                        break
                
                if test_data_start is None:
                    return "No test data found in CSV file", 400
                
                # Read only the test data part (from header onwards)
                data_to_analyse = pd.read_csv(file_path, skiprows=test_data_start)
            else:
                # Current session file: contains only test data, use session data for patient info
                data_to_analyse = pd.read_csv(file_path)
                # Use session data for patient information
                patient_data = session.get("user_data", {})
            
        except Exception as e:
            return f"Error reading CSV file: {str(e)}", 400
    else:
        return "File not found or invalid file path", 400  # Return error if file path is invalid

    lambda_L_all = calc_lambda("L", data_to_analyse)
    dicho_l_total=session["n_dicho"]
    dicho_l_valid=session["n_valid"]
    data_to_analyse=eliminate_dominance(data_to_analyse)  # filter out 'dominance'
    lambda_L = calc_lambda("L", data_to_analyse)
    dicho_l_filtered = session["n_valid"]
    
    # Use patient data - either from external CSV file or from session
    user_data = patient_data if patient_data else session.get("user_data", {})
    
    # Set registered flag based on file type and available data
    if is_external_file:
        is_registered = bool(patient_data)  # True if we found patient data in external file
    else:
        is_registered = get_register_flag()  # Use session flag for current session data
    
    result_data={
        "dicho_l_total": dicho_l_total,
        "dicho_l_valid": dicho_l_valid,
        "dicho_l_filtered": dicho_l_filtered,
        "lambda_L_all": lambda_L_all,
        "lambda_L": lambda_L,
    }
    plot_result(user_data.get("age", 15), lambda_L)
    return render_template('show_data.html', userdata=user_data, results=result_data, registered=is_registered)

def eliminate_dominance(data):
    # eliminate 'dominance' when subject always hears the same of two sounds, independent of 'G' or 'D'
    session["n_eliminated"] = 0
    new_data=data

    for idx in range(len(tab_paires)):

        elim_index = []
        #r1 = list of all results where "pair1" is played
        r1 = select_elements(data[data.STIMULUS == tab_paires[idx]["pair1"]])
        elim_index.append(get_index_list())

        # r2 = list of all results where "pair2" is played
        r2 = select_elements(data[data.STIMULUS == tab_paires[idx]["pair2"]])
        elim_index.append(get_index_list())

        # elim_list = list of all indices where either pair1 or pair2 was played
        elim_list = elim_index[0] + elim_index[1]
        #Logic test: All elements of r1 AND all elements of r2 are equal; and r1 and r2 are opposite (D:G or G:D)
        eliminate = test_equality(r1) & test_equality(r2) & opposite(r1, r2)

        if eliminate:
            session["n_eliminated"] += len(elim_list)
            # Drop rows in elim_list, but don't reset the index
            new_data = new_data.drop(elim_list)
    print("eliminated total ", session["n_eliminated"])
    return new_data


@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    app.run(debug=False)