from flask import Flask, render_template, request, redirect, url_for,send_file, session
from flask_bootstrap import Bootstrap5
import pandas as pd
import matplotlib.pyplot as plt
import math
from datetime import datetime
import csv
import os
from io import BytesIO, TextIOWrapper

app = Flask(__name__)
app.secret_key='1234'
Bootstrap5(app)

#Sound files, ordered alphabetically
sound_files = ['bal_dalle.wav', 'bal_gale.wav', 'bal.wav','bar_gare.wav','bar_tard.wav',
               'bar.wav','base.wav','basse_casse.wav','basse_passe.wav', 'basse.wav',
               'cage.wav','caille.wav', 'cale.wav', 'car_dard.wav', 'car_tard.wav',
               'car.wav','case_gaz.wav','case.wav','casse_basse.wav','casse_passe.wav',
               'casse.wav','dalle_bal.wav','dalle_gale.wav','dalle.wav','dard_car.wav',
               'dard_par.wav','dard_tard.wav','dard.wav','gage_page.wav','gage.wav',
               'gale_bal.wav','gale_dalle.wav','gale.wav','gare_bar.wav','gare_tard.wav',
               'gare.wav','gaz_case.wav','gaz.wav','page_gage.wav','page.wav',
               'paille_taille.wav','paille.wav','par_dard.wav','par.wav','passe_basse.wav',
               'passe_casse.wav','passe.wav','taille_paille.wav','taille.wav','tard_bar.wav',
               'tard_car.wav','tard_dard.wav','tard_gare.wav','tard.wav','tasse.wav'
               ]

codage = ['L', 'L', 'S', 'L', 'VL',
          'S', 'S', 'VL', 'V', 'S',
          'S', 'S', 'S', 'VL', 'L',
          'S', 'V', 'S', 'VL', 'L',
          'S', 'L', 'L', 'S', 'VL',
          'VL', 'V', 'S', 'VL', 'S',
          'L', 'L', 'S', 'L', 'VL',
          'S', 'V', 'S', 'VL', 'S',
          'L', 'S', 'VL', 'S', 'V',
          'L', 'S', 'L', 'S', 'VL',
          'L', 'V', 'VL', 'S', 'S'
          ]
#Index array for 'Training', pointing to "L","V" and "VL" single sound files
# tr_index= [2,5,6,9,10,11,12,15,17,20,23,27,29,32,35,37,39,41,43,46,48,53,54]

#Index array for "Training" sounds, only "L" sounds
tr_index= [2,5,15,20,23,32,35,41,46,48,53]

#Index array for 4x36=144 dichotomic sound files with "L", "V" and "VL" pairs
# di_index = [44,16,38,50,42,16,4,45,52,44,22,51,18,47,3,51,21,13,49,19,36,25,14,28,26,0,34,8,24,33,36,40,7,26,31,8,
#             8,36,28,14,25,36,49,19,34,8,31,26,7,40,33,26,0,24,4,45,16,42,50,38,51,21,52,44,13,3,16,47,18,51,22,44,
#             16,51,18,50,44,21,38,51,3,45,4,13,22,42,16,47,44,52,36,49,19,33,26,28,0,14,7,34,8,40,36,25,31,24,8,26,
#             36,26,7,14,8,0,28,26,33,19,49,24,31,25,36,40,8,34,16,4,45,3,51,38,21,50,18,52,44,47,16,42,22,13,44,51]

#Index array for 4x12 = 48 dichotomic sound files, only with "L" pairs
di_index = [50,45,22,47,3,21,19,14,0,33,40,31,14,19,31,40,33,0,45,50,21,3,47,22,50,21,3,45,22,47,19,33,0,14,40,31,14,
            0,33,19,31,40,45,3,21,50,47,22]

# sounds_L=[50,45,22,47,3,21,19,14,0,33,40,31]

tab_paires = {"pair1": "bal/dalle",
              "pair2": "dalle/bal"
              }, {
    "pair1": "bar/gare",
    "pair2": "gare/bar"
}, {
    "pair1": "car/tard",
    "pair2": "tard/car"
}, {
    "pair1": "casse/passe",
    "pair2": "passe/casse"
}, {
    "pair1": "dalle/gale",
    "pair2": "gale/dalle"
}, {
    "pair1": "paille/taille",
    "pair2": "taille/paille"
}, {
    "pair1": "basse/passe",
    "pair2": "passe/basse"
}, {
    "pair1": "case/gaz",
    "pair2": "gaz/case"
}, {
    "pair1": "dard/tard",
    "pair2": "tard/dard"
}, {
    "pair1": "bar/tard",
    "pair2": "tard/bar"
}, {
    "pair1": "basse/casse",
    "pair2": "casse/basse"
}, {
    "pair1": "car/dard",
    "pair2": "dard/car"
}, {
    "pair1": "dard/par",
    "pair2": "par/dard"
}, {
    "pair1": "gage/page",
    "pair2": "page/gage"
}, {
    "pair1": "gare/tard",
    "pair2": "tard/gare"
}

#Client output to CSV file - start with header
client_header=["BLOC","STIMULUS","REPONSE","ERREUR","OGVOIS","ODVOIS","REPONSVOIS","CODAGE"]


def calculate_age(b_date):
    birthdate = datetime.strptime(b_date, "%d/%m/%Y")
    today = datetime.today()
    age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
    return age

def test_nan(element):
    if pd.isna(element):
        return True
    else:
        return False

def select_elements(pairs):
    global index_list
    pair_list = []
    index_list = []
    for l in range(0, len(pairs)):
        el = pairs.iloc[l].tolist()[2]
        ix = pairs.iloc[l].name
        if not test_nan(el):
            pair_list.append(el)
            index_list.append(int(ix))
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




@app.route('/')
def home():
    return render_template("index.html")


@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        # Get the current date and time
        x = datetime.now()

        # Extract the last two digits of the year, month, and day
        yy = x.strftime("%y")  # Last two digits of the year
        mm = x.strftime("%m")  # Month
        dd = x.strftime("%d")  # Day

        # Get the data from the form
        data = request.form
        last_name = data["last_name"]
        birth_date = data["birthDate"]
        gender = data["gender"]
        age=calculate_age(birth_date)

        # Format the birth date as DDMMYYYY
        birth_date_formatted = datetime.strptime(birth_date, "%d/%m/%Y").strftime("%d%m%Y")

        # Construct the filename with current date, last name, and birth date
        filename = f"{yy}{mm}{dd}_{last_name}_{birth_date_formatted}.csv"

        # Store the filename in the session
        session['filename'] = filename

        # Check if the file already exists and delete it
        if os.path.exists(filename):
            os.remove(filename)

        # Create and initialize a new file with the header
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(client_header)  # Write the header to the new file

        return redirect(url_for("home"))
    return render_template("register.html")

@app.route('/training')
def training():
    index = 0
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/play_training')
def play_training():
    index = int(request.args.get('index', 0))
    if index >= len(tr_index):
        index = 0  # Reset the index if it goes out of bounds
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/dicho_test')
def dicho_test():
    index=0
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)

@app.route('/play_dicho',methods=['GET', 'POST'])
def play_dicho():

    index = int(request.args.get('index', 0))
    if index >= len(di_index):
        index = 0  # Reset the index if it goes out of bounds

    if request.method == "POST":
        data = request.form
        choice = data.get("option")
        choice_map = {"Right": "D", "Left": "G"}
        c = choice_map.get(choice, choice)  # Default to choice if not in choice_map

        bloc=int(index/12)+1
        stimulus=sound_files[di_index[index]].split(".")[0]
        code=codage[di_index[index]]
        c_data = [f"bloc "+str(bloc), str(stimulus),c, "", "", "", "", code]

        # Retrieve the filename from the session
        filename = session.get('filename', 'client_data.csv')  # Fallback to 'client_data.csv' if not found

        # Read the existing CSV file and check for the current index
        existing_data = []
        found = False
        with open(filename, 'r', newline='') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if row[0] == str(index + 1):
                    # Replace the existing record with the new data
                    existing_data.append(c_data)
                    found = True
                else:
                    existing_data.append(row)

        # If the current index wasn't found in the file, append it
        if not found:
            existing_data.append(c_data)

        # Write the updated data back to the file
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            for row in existing_data:
                writer.writerow(row)

        return redirect(url_for("play_dicho", index=index+1))
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)

@app.route('/download_csv',methods=['GET'])
def download_csv():
    output = BytesIO()
    wrapper = TextIOWrapper(output, 'utf-8', newline='')
    writer = csv.writer(wrapper)

    # Retrieve the filename from the session
    filename = session.get('filename', 'client_data.csv')  # Fallback to 'client_data.csv' if not found

    # Read the data from the CSV file and write it to the output stream
    with open(filename, 'r', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            writer.writerow(row)

    wrapper.flush()
    output.seek(0)
    wrapper.detach()

    return send_file(output, mimetype='text/csv', download_name=filename, as_attachment=True)


@app.route("/analyse")
def analyse_data():
    global test_data
    test_data = pd.read_csv("Subject_2.csv")
    # Example data point
    age = 7.5  # Age of person
    value = 1.5  # Lambda-L value of person

    # Reference data
    reference_ages = [4, 5, 6, 7, 8, 9, 10, 15]  # Reference ages
    reference_values = [0.295, 0.480, 0.865, 0.889, 1.055, 1.078, 1.066, 1.288]  # Reference values "L"
    confidence_intervals = [0.76, 0.36, 0.24, 0.37, 0.22, 0.27, 0.23, 0.37]

    lambda_L_all=calc_lambda("L")
    lambda_V_all=calc_lambda("V")
    lambda_VL_all=calc_lambda("VL")

    # FOR LOOP TO ELIMINATE 'DOMINANCE' PAIRS
    # = subject always hears the same of two sounds, independent of where the sound is coming from

    for idx in range(len(tab_paires)):
        elim_index = []
        #r1 = list of all results where "pair1" is played
        r1 = select_elements(test_data[test_data.STIMULUS == tab_paires[idx]["pair1"]])
        elim_index.append(index_list)
        # r2 = list of all results where "pair2" is played
        r2 = select_elements(test_data[test_data.STIMULUS == tab_paires[idx]["pair2"]])
        elim_index.append(index_list)
        # elim_list = list of all indices where either pair1 or pair2 was played
        elim_list = elim_index[0] + elim_index[1]
        #Logic test: All elements of r1 AND all elements of r2 are equal; and r1 and r2 are opposite (D:G or G:D)
        eliminate = test_equality(r1) & test_equality(r2) & opposite(r1, r2)
        if eliminate:
            for i in range(len(elim_list)):
                print("Eliminate = ", elim_list[i])
                test_data = test_data.drop(elim_list[i])

    lambda_L=calc_lambda("L")
    lambda_V=calc_lambda("V")
    lambda_VL=calc_lambda("VL")

    #Plot the reference value and the analysis results

# Create the plot
    plt.figure()
    plt.plot(reference_ages, reference_values, label='Reference', color='blue')
    plt.fill_between(
        reference_ages,
        [v - ci for v, ci in zip(reference_values, confidence_intervals)],
        [v + ci for v, ci in zip(reference_values, confidence_intervals)],
        color='blue', alpha=0.2, label='Confidence Interval'
    )
    plt.scatter(age, value, color='red', label='Data Point', zorder=5)
    plt.title('Comparison with reference data and confidence intervals')
    plt.xlabel('Age')
    plt.ylabel('Lambda-L')
    plt.legend()
    plt.grid(True)

    # Save the plot as a static image
    plot_path = os.path.join('static', 'plot.png')
    plt.savefig(plot_path)
    plt.close()

    return render_template('show_data.html')

def calc_lambda(vois):
    # Extract replies into a new dataframe; exclude NaN values and convert to list
    data_L = test_data[test_data.CODAGE == vois]["REPONSE"]
    data_L_list = data_L.dropna().tolist()
    # Calculate the lambda values for each data sample
    n_d = data_L_list.count("D")
    n_g = data_L_list.count("G")
    return math.log((n_d + 1) / (n_g + 1))


@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    app.run(debug=False)