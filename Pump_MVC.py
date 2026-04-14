#region imports
import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import PyQt5.QtWidgets as qtw

# importing from previous work on least squares fit
from LeastSquares import LeastSquaresFit_Class
#endregion

#region class definitions
class Pump_Model():
    """
    This is the pump model.  It just stores data.
    """
    def __init__(self): #pump class constructor
        #create some class variables for storing information
        self.PumpName = ""
        self.FlowUnits = ""
        self.HeadUnits = ""

        # place to store data from file
        self.FlowData = np.array([])
        self.HeadData = np.array([])
        self.EffData = np.array([])

        # place to store coefficients for cubic fits
        self.HeadCoefficients = np.array([])
        self.EfficiencyCoefficients = np.array([])

        # create two instances (objects) of least squares class
        self.LSFitHead=LeastSquaresFit_Class()
        self.LSFitEff=LeastSquaresFit_Class()

class Pump_Controller():
    def __init__(self):
        self.Model = Pump_Model()
        self.View = Pump_View()
    
    #region functions to modify data of the model
    def ImportFromFile(self, data):
        """
        This processes the list of strings in data to build the pump model
        :param data: list of strings read from pump file
        :return: 
        """
        self.Model.PumpName = data[0].strip()  # first line is pump name
        # data[1] is the column header line (flow, head, efficiency) - skip it
        # data[2] is the units line
        L = data[2].split()
        self.Model.FlowUnits = L[0].strip()   # first token = flow units (e.g. gpm)
        self.Model.HeadUnits = L[1].strip()   # second token = head units (e.g. ft)

        # extracts flow, head and efficiency data and calculates coefficients
        self.SetData(data[3:])
        self.updateView()
    
    def SetData(self, data):
        '''
        Expects three columns of data in an array of strings with space delimiter.
        Parse each line and build arrays.
        :param data: list of strings, each containing flow, head, efficiency values
        :return:
        '''
        # erase existing data
        self.Model.FlowData = np.array([])
        self.Model.HeadData = np.array([])
        self.Model.EffData = np.array([])

        # parse new data
        for L in data:
            L = L.strip()
            if len(L) == 0:   # skip blank lines
                continue
            Cells = L.split()  # parse the line into an array of strings
            self.Model.FlowData = np.append(self.Model.FlowData, float(Cells[0].strip()))  # flow
            self.Model.HeadData = np.append(self.Model.HeadData, float(Cells[1].strip()))  # head
            self.Model.EffData  = np.append(self.Model.EffData,  float(Cells[2].strip()))  # efficiency

        # call least squares fit for head and efficiency
        self.LSFit()
        
    def LSFit(self):
        '''Fit cubic polynomial using Least Squares'''
        self.Model.LSFitHead.x = self.Model.FlowData
        self.Model.LSFitHead.y = self.Model.HeadData
        self.Model.LSFitHead.LeastSquares(3)  # calls LeastSquares function of LSFitHead object

        self.Model.LSFitEff.x = self.Model.FlowData
        self.Model.LSFitEff.y = self.Model.EffData
        self.Model.LSFitEff.LeastSquares(3)   # calls LeastSquares function of LSFitEff object
    #endregion

    #region functions interacting with view
    def setViewWidgets(self, w):
        self.View.setViewWidgets(w)

    def updateView(self):
        self.View.updateView(self.Model)
    #endregion


class Pump_View():
    def __init__(self):
        """
        In this constructor, I create some QWidgets as placeholders until they get defined later.
        """
        self.LE_PumpName  = qtw.QLineEdit()
        self.LE_FlowUnits = qtw.QLineEdit()
        self.LE_HeadUnits = qtw.QLineEdit()
        self.LE_HeadCoefs = qtw.QLineEdit()
        self.LE_EffCoefs  = qtw.QLineEdit()
        self.ax     = None
        self.canvas = None

    def updateView(self, Model):
        """
        Put model parameters in the widgets.
        :param Model:
        :return:
        """
        self.LE_PumpName.setText(Model.PumpName)
        self.LE_FlowUnits.setText(Model.FlowUnits)
        self.LE_HeadUnits.setText(Model.HeadUnits)
        self.LE_HeadCoefs.setText(Model.LSFitHead.GetCoeffsString())
        self.LE_EffCoefs.setText(Model.LSFitEff.GetCoeffsString())
        self.DoPlot(Model)

    def DoPlot(self, Model):
        """
        Create the plot with dual y-axes: Head (left) and Efficiency (right).
        :param Model:
        :return:
        """
        # Get smoothed curve data and R² values from least-squares fits
        headx, heady, headRSq = Model.LSFitHead.GetPlotInfo(3, npoints=500)
        effx,  effy,  effRSq  = Model.LSFitEff.GetPlotInfo(3,  npoints=500)

        axes = self.ax
        axes.cla()  # clear previous plot

        # Create a twin y-axis on the right for efficiency
        if hasattr(self, 'ax2') and self.ax2 is not None:
            self.ax2.cla()
        else:
            self.ax2 = axes.twinx()

        ax2 = self.ax2

        # --- Plot Head data (scatter) and fit curve on left axis ---
        axes.plot(Model.FlowData, Model.HeadData,
                  'o', color='black', label='Head')
        axes.plot(headx, heady,
                  '--', color='black', label=f'Head($R^2$ = {headRSq:.3f})')

        # --- Plot Efficiency data (scatter) and fit curve on right axis ---
        ax2.plot(Model.FlowData, Model.EffData,
                 '^', color='black', label='Efficiency')
        ax2.plot(effx, effy,
                 ':', color='black', label=f'Efficiency($R^2$ = {effRSq:.3f})')

        # --- Axis labels ---
        axes.set_xlabel(f'Flow Rate ({Model.FlowUnits})')
        axes.set_ylabel(f'Head ({Model.HeadUnits})\nEfficiency (%)')
        ax2.set_ylabel('Efficiency (%)')

        # --- Title ---
        axes.set_title('Pump Head and Efficiency Curves')

        # --- Legends: combine both axes into one legend ---
        lines1, labels1 = axes.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        axes.legend(lines1 + lines2, labels1 + labels2, loc='upper right')

        self.canvas.draw()

    def setViewWidgets(self, w):
        self.LE_PumpName, self.LE_FlowUnits, self.LE_HeadUnits, \
        self.LE_HeadCoefs, self.LE_EffCoefs, self.ax, self.canvas = w
        self.ax2 = None  # will be created on first plot
#endregion
