
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from tqdm import tqdm

class EfficientFrontier:
    def __init__(self, expected_returns, cov_matrix, risk_free_rate=0.0):
        """
        :param expected_returns: pd.Series of expected returns for each asset.
        :param cov_matrix: pd.DataFrame covariance matrix of asset returns (SIGMA).
        :param risk_free_rate: Float, annual risk free rate.
        """
        self.expected_returns = expected_returns
        self.cov_matrix = cov_matrix
        self.risk_free_rate = risk_free_rate
        self.assets = expected_returns.index.tolist()
        self.n_assets = len(self.assets)

    def portfolio_variance(self, weights):
        """
        :param weights: pd.Series of weights for each asset.
        :return: Float, portfolio variance.
        riesgo de la cartera como una funcion cuadratica de los pesos
        Esta es la funcion objetivo que queremos minimizar
        \sigma^2(x) = w^T * \Sigma * w
        """
        return weights.T @ self.cov_matrix @ weights

    def portfolio_return(self, weights):
        """
        :param weights: pd.Series of weights for each asset.
        :return: Float, portfolio return.
        Mide el rendimiento de la cartera. Se utiliza como una restriccion en la opt.
        E[R_p] = w^T * E[R]
        """
        return weights.T @ self.expected_returns

    def portfolio_volatility(self, weights):
        """
        Std dev de la cartera. Es la raiz cuadrada de la varianza.
        """
        return np.sqrt(self.portfolio_variance(weights))

    def minimize_volatility(self, target_return, constraints=None):
        """
        Minimize volatility for a given target return.
        """
        args = ()
        
        # Base Constraints:
        # 1. Sum of weights = 1
        # 2. Portfolio Return = Target Return
        # Asegura que la suma de w sea igual a 1.
        # Para la eff. front. se fija un rendimiento minimo y se busca minimizar la varianza
        # para ese nivel.
        cons = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
            {'type': 'eq', 'fun': lambda x: self.portfolio_return(x) - target_return}
        ]
        # opcionales, permite agregar restricciones de Asset Class ylimites individuales como los del R.
        if constraints:
            cons.extend(constraints)

        # Bounds (0, 1) for long only
        bounds = tuple((0, 1) for _ in range(self.n_assets))
        
        # Initial Guess
        init_guess = self.n_assets * [1. / self.n_assets,]
        # SLSQP: Sequential Least Squares Programming
        # Solver preferido para la MVO en Python
        result = minimize(self.portfolio_variance, init_guess, args=args,
                          method='SLSQP', bounds=bounds, constraints=cons)
        
        return result

    def compute_frontier(self, n_points=50, custom_constraints=None, silent=False):
        """
        Compute the efficient frontier.
        """
        min_ret = self.expected_returns.min()
        max_ret = self.expected_returns.max()
        
        # Avoid numerical issues at boundaries
        target_returns = np.linspace(min_ret, max_ret - 0.0001, n_points)
        
        frontier_data = []
        
        iterator = tqdm(target_returns, desc="Computing Frontier", disable=silent)
        for target in iterator:
            res = self.minimize_volatility(target, custom_constraints)
            if res.success:
                vol = np.sqrt(res.fun) * np.sqrt(252) # Annualize volatility
                ret = target * 252 # Annualize return? 
                # R script logic:
                # rendimientio_value calculated as: ((1 + (last / first - 1))^(1/years)) - 1 (CAGR?)
                # OR simple returns?
                # R script line 335: sol$solution %*% (rend_esp) * 100
                # But input expected returns?
                # Usually efficient frontier inputs are already annualized or we annualize output.
                # Assuming inputs are annualized if they came from 'Rendimiento_Final' which looks like 0.10 (10%).
                
                # If inputs are annualized:
                vol_ann = np.sqrt(res.fun) * 100 # If matrix is annual cov? 
                # Check R script:
                # Volatilidad = sd(rendimientos) * sqrt(252)
                # Covariance calculated on daily returns.
                # eff[i,"Std.Dev"]<-sqrt(sum(sol$solution*colSums((sigma*sol$solution))))*100*sqrt(252)
                # So inputs (sigma) are DAILY covariance.
                # And expected returns (rend_esp)?
                # R Script line 436: rend_esp<-donde_estoy3$Rendimiento_Final
                # R script line 185: CAGR formula. So rend_esp is Annualized Return.
                
                # WAIT. if sigma is daily, and rend_esp is annual.
                # Objective fun in R maximize: x^T * rend_esp (Annual)
                # Risk in R: x^T * Sigma (Daily) * x
                # We need to be careful.
                # Usually we optimize utility: mu - lambda * sigma.
                # Or Min Var s.t. Ret = Target.
                
                # In R `eff.frontier.min2`:
                # solve.QP(Dmat=sigma, dvec=0 ...) -> Unused dvec?
                # No, dvec is 0. So Minimize x'Dx (Variance).
                # Constraints: sum(x)=1, x'mu = target.
                # So we are minimizing DAILY Variance subject to ANNUAL Return target.
                
                # My implementation above: minimize `weights.T @ cov_matrix @ weights`
                # If cov_matrix is daily, result is daily variance.
                # target_return is annual.
                # Constraint: `weights.T @ expected_returns == target_return`
                # This matches R logic if I provide Daily Covariance and Annual Expected Returns.
                
                vol_annual = np.sqrt(res.fun) # Input matrix is already annual
                
                sharpe = (target - self.risk_free_rate) / vol_annual if vol_annual > 0 else 0
                
                point = {
                    'return': target * 100, # Percent
                    'volatility': vol_annual * 100, # Percent
                    'sharpe': sharpe,
                    'weights': res.x
                }
                frontier_data.append(point)
                
        df = pd.DataFrame(frontier_data)
        return df

