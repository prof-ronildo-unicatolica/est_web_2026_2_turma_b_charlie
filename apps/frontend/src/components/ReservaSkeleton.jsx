export default function ReservaSkeleton({ count = 3 }) {
  return (
    <div className="d-flex flex-column gap-3">
      {Array.from({ length: count }).map((_, index) => (
        <div key={index} className="card shadow-sm border-0 placeholder-glow" aria-hidden="true">
          <div className="card-body p-4">
            {/* Linha do título e badge de status */}
            <div className="d-flex justify-content-between align-items-start mb-3">
              <div>
                <h5 className="card-title placeholder-glow mb-1">
                  <span className="placeholder col-7 bg-primary"></span>
                </h5>
                <p className="placeholder-glow mb-0">
                  <span className="placeholder col-5 bg-secondary"></span>
                </p>
              </div>
              <span className="placeholder col-2 py-2 bg-success rounded-pill"></span>
            </div>

            {/* Linha de datas */}
            <div className="d-flex gap-4 mb-3">
              <div>
                <span className="placeholder col-8 bg-light border d-block mb-1" style={{ height: '12px' }}></span>
                <span className="placeholder col-6 bg-secondary d-block" style={{ height: '16px' }}></span>
              </div>
              <div>
                <span className="placeholder col-8 bg-light border d-block mb-1" style={{ height: '12px' }}></span>
                <span className="placeholder col-6 bg-secondary d-block" style={{ height: '16px' }}></span>
              </div>
            </div>

            {/* Linha de valor e botões */}
            <div className="d-flex justify-content-between align-items-center pt-3 border-top">
              <span className="placeholder col-3 py-2 bg-primary"></span>
              <div className="d-flex gap-2">
                <span className="placeholder col-4 py-2 bg-info"></span>
                <span className="placeholder col-4 py-2 bg-danger"></span>
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}