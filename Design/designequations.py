import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(rf"""
    ## Top Level Requirements


    |Parameter|Target|Notes |
    |---|---|---|
    |Bandwidth|10 mHz||
    |Channels|1||
    |Sample Rate|100 MSPS||
    |Vertical Range|10 mV/div - 5 V/div||
    |Input impedance|1M$\Omega$, 15 pF| Compatible with standard 10x probes|
    |Coupling|AC/DC||
    |Max Safe Input|$\pm$ 50 V, No mains||
    |Record Length|100s of k samples|520 KB SRAM|
    |Display |Stream to laptop over USB at 1 MB/s|||
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## ADC & MCU Selection
    MCU: [RP2354B](https://pip-assets.raspberrypi.com/categories/1214-rp2350/documents/RP-008374-DS-1-rp2350-product-brief.pdf)

    ADC: [ADC08100CIMTC/NOPB](https://www.digikey.com/en/products/detail/texas-instruments/ADC08100CIMTC-NOPB/355378)

    ## Gain Plan
    """)
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
