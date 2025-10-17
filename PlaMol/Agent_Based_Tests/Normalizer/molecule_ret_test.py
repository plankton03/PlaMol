from rdkit import Chem
mol = Chem.MolFromSmiles("CN(C)Cc1ccnc(c2cccc(NC3C([N+]([O-])=O)=CC=N3)c2)c1")
print(Chem.MolToSmiles(mol, canonical=True))
from rdkit.Chem import inchi
inchikey = inchi.MolToInchiKey(mol)
print(inchikey)

